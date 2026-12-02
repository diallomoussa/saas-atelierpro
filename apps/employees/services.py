"""Services de paie : calcul et clôture des périodes.

Toutes les requêtes utilisent `all_objects` (et non `objects`) :
les services de paie sont appelés hors contexte HTTP (tests, tâches
planifiées, exports) et `TenantManager` renverrait un ensemble vide
sans contexte tenant.
"""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.employees.models import (
    Employee,
    EmployeeGarmentRate,
    PayrollLine,
    PayrollPeriod,
    get_effective_rate,
)
from apps.employees.models import EmployeePayment
from apps.orders.models import Order, OrderItem
from apps.production.models import ProductionProgress


def _active_employees_with_pay(tenant):
    """Employés actifs ayant un mode de rémunération configuré."""
    qs = Employee.all_objects.filter(tenant=tenant, is_active=True, is_deleted=False)
    result = []
    for emp in qs:
        if emp.salary_type == Employee.SalaryType.MONTHLY and emp.monthly_salary:
            result.append(emp)
        elif emp.salary_type == Employee.SalaryType.PER_COMPLETE and (
            emp.price_per_complet
            or EmployeeGarmentRate.all_objects.filter(
                employee=emp, is_deleted=False
            ).exists()
        ):
            result.append(emp)
    return result


def _completed_orders_credited_to(employee, period):
    """Commandes COMPLETED sur la période dont l'employé a terminé la dernière étape."""
    result = []
    orders = Order.all_objects.filter(
        tenant=employee.tenant, status=Order.Status.COMPLETED, is_deleted=False
    )
    for order in orders:
        # `all_objects` obligatoire : les related managers utilisent
        # TenantManager (vide hors contexte). On charge explicitement.
        all_progress = list(
            ProductionProgress.all_objects.filter(
                order=order, is_deleted=False
            ).select_related("stage", "assigned_employee")
        )
        if not all_progress:
            continue

        last_stage_progress = max(all_progress, key=lambda p: p.stage.order)
        if last_stage_progress.assigned_employee_id != employee.pk:
            continue
        if last_stage_progress.completed_at is None:
            continue
        completed_date = last_stage_progress.completed_at.date()
        if not (period.start_date <= completed_date <= period.end_date):
            continue
        result.append(order)
    return result


def _compute_per_complete_base(employee, period):
    """Calcule le montant dû à la pièce pour la période.

    Retourne (base_amount, details) où details contient le détail par commande.
    """
    orders = _completed_orders_credited_to(employee, period)
    total = Decimal("0")
    per_order = []

    for order in orders:
        order_total = Decimal("0")
        items_detail = []
        items = OrderItem.all_objects.filter(
            order=order, is_deleted=False
        ).select_related("measurement__garment_type")

        for item in items:
            if not item.measurement:
                # Un item sans mesure ne peut pas être payé à la pièce :
                # on ne connaît pas le type de vêtement → tarif inconnu.
                continue
            garment_type = item.measurement.garment_type
            rate = get_effective_rate(employee, garment_type)
            if rate is None:
                continue
            line = rate * item.quantity
            order_total += line
            items_detail.append({
                "description": item.description,
                "quantity": item.quantity,
                "garment_type": garment_type.name,
                "rate": str(rate),
                "line_total": str(line),
            })
        if order_total > 0:
            per_order.append({
                "order_reference": order.reference,
                "order_total": str(order_total),
                "items": items_detail,
            })
            total += order_total

    return total, {"orders": per_order}


def _compute_monthly_base(employee, period):
    """Calcule le montant dû au mois (salaire plein, sans prorata au MVP)."""
    base = employee.monthly_salary or Decimal("0")
    return base, {"monthly_salary": str(base), "period": period.label}


def compute_payroll_line(employee, period):
    """Calcule une ligne de paie (non sauvegardée) pour un employé sur une période."""
    if employee.salary_type == Employee.SalaryType.MONTHLY:
        base, details = _compute_monthly_base(employee, period)
    else:
        base, details = _compute_per_complete_base(employee, period)

    # Avances versées sur la période
    advances = sum(
        (p.amount for p in EmployeePayment.all_objects.filter(
            tenant=employee.tenant,
            employee=employee,
            payment_type=EmployeePayment.PaymentType.ADVANCE,
            payment_date__range=(period.start_date, period.end_date),
            is_deleted=False,
        )),
        Decimal("0"),
    )

    # Retenues sur salaire
    deductions = sum(
        (p.amount for p in EmployeePayment.all_objects.filter(
            tenant=employee.tenant,
            employee=employee,
            payment_type=EmployeePayment.PaymentType.DEDUCTION,
            payment_date__range=(period.start_date, period.end_date),
            is_deleted=False,
        )),
        Decimal("0"),
    )

    # Paiements déjà effectués (salaire, compléments, primes)
    paid = sum(
        (p.amount for p in EmployeePayment.all_objects.filter(
            tenant=employee.tenant,
            employee=employee,
            payment_type__in=[
                EmployeePayment.PaymentType.SALARY,
                EmployeePayment.PaymentType.COMPLET,
                EmployeePayment.PaymentType.BONUS,
            ],
            payment_date__range=(period.start_date, period.end_date),
            is_deleted=False,
        )),
        Decimal("0"),
    )

    net_due = base - advances - deductions
    balance = net_due - paid

    return PayrollLine(
        tenant=employee.tenant,
        period=period,
        employee=employee,
        base_amount=base,
        advances=advances,
        deductions=deductions,
        net_due=net_due,
        paid=paid,
        balance=balance,
        details=details,
    )


def compute_all_preview_lines(period):
    """Retourne les lignes calculées à la volée pour la période (non sauvegardées)."""
    employees = _active_employees_with_pay(period.tenant)
    return [compute_payroll_line(emp, period) for emp in employees]


@transaction.atomic
def close_payroll_period(period, user):
    """Clôture une période : calcule et fige les lignes en base."""
    if period.is_closed:
        raise ValueError("Cette période est déjà clôturée.")

    # Supprimer d'éventuelles lignes déjà présentes
    PayrollLine.all_objects.filter(period=period).delete()

    employees = _active_employees_with_pay(period.tenant)
    created = 0
    for emp in employees:
        line = compute_payroll_line(emp, period)
        line.save()
        created += 1

    period.is_closed = True
    period.closed_at = timezone.now()
    period.closed_by = user
    period.save(update_fields=["is_closed", "closed_at", "closed_by", "updated_at"])
    return created