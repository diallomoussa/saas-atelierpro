"""Services d'agrégation pour le tableau de bord et les rapports.

Toutes les requêtes utilisent `all_objects.filter(tenant=...)` pour
fonctionner indépendamment du contexte tenant (tests, tâches de fond).
"""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

from dateutil.relativedelta import relativedelta
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils import timezone

from apps.catalog.models import ReadyToWearSale
from apps.catalog.models import ReadyToWearSale
from apps.clients.models import Client
from apps.employees.models import Employee
from apps.inventory.models import StockItem
from apps.orders.models import Order
from apps.payments.models import Expense, Payment
from apps.production.models import ProductionProgress


# ---------------------------------------------------------------------
# Dashboard — KPI du mois
# ---------------------------------------------------------------------
def get_dashboard_kpis(tenant) -> dict:
    today = timezone.localdate()
    month_start = today.replace(day=1)

    orders_qs = Order.all_objects.filter(tenant=tenant, is_deleted=False)

    total_orders = orders_qs.count()
    in_progress = orders_qs.filter(
        status__in=[Order.Status.CONFIRMED, Order.Status.IN_PRODUCTION]
    ).count()
    completed = orders_qs.filter(status=Order.Status.COMPLETED).count()
    # Une commande "completed" (production terminée) est considérée comme
    # déjà traitée et n'est PAS comptée comme "en retard" pour la livraison.
    # Seules les commandes encore en cours de production (confirmed, in_production)
    # avec une date de livraison dépassée sont en retard.
    overdue = orders_qs.filter(delivery_date__lt=today).filter(
        status__in=[Order.Status.CONFIRMED, Order.Status.IN_PRODUCTION]
    ).count()

    clients_total = Client.all_objects.filter(tenant=tenant, is_deleted=False).count()

    # CA = paiements sur commandes + ventes prêt-à-porter
    revenue_orders = (
        Payment.all_objects.filter(
            tenant=tenant,
            is_deleted=False,
            payment_date__gte=month_start,
            payment_date__lte=today,
        ).aggregate(s=Sum("amount"))["s"]
        or Decimal("0")
    )
    revenue_sales = (
        ReadyToWearSale.all_objects.filter(
            tenant=tenant,
            is_deleted=False,
            sale_date__gte=month_start,
            sale_date__lte=today,
        ).aggregate(s=Sum("total_price"))["s"]
        or Decimal("0")
    )
    revenue_month = revenue_orders + revenue_sales
    # Dépenses du mois — total + décomposition
    expenses_qs = Expense.all_objects.filter(
        tenant=tenant,
        is_deleted=False,
        expense_date__gte=month_start,
        expense_date__lte=today,
    )
    expenses_month = (
        expenses_qs.aggregate(s=Sum("amount"))["s"] or Decimal("0")
    )
    expenses_fabric_month = (
        expenses_qs.filter(category=Expense.Category.FABRIC)
        .aggregate(s=Sum("amount"))["s"]
        or Decimal("0")
    )
    expenses_other_month = expenses_month - expenses_fabric_month
    profit_month = revenue_month - expenses_month

    return {
        "total_orders": total_orders,
        "in_progress": in_progress,
        "completed": completed,
        "overdue": overdue,
        "clients_total": clients_total,
        "revenue_month": revenue_month,
        "expenses_month": expenses_month,
        "profit_month": profit_month,
        "expenses_fabric_month": expenses_fabric_month,
        "expenses_other_month": expenses_other_month,
    }


# ---------------------------------------------------------------------
# Dashboard — graphiques
# ---------------------------------------------------------------------
def get_sales_chart(tenant, months: int = 6) -> dict:
    """CA (paiements) par mois sur N mois glissants, mois vides à 0."""
    today = timezone.localdate()
    first_month = (today.replace(day=1) - relativedelta(months=months - 1))

    qs = (
        Payment.all_objects.filter(
            tenant=tenant,
            is_deleted=False,
            payment_date__gte=first_month,
        )
        .annotate(month=TruncMonth("payment_date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )

    by_month = {row["month"].strftime("%Y-%m"): float(row["total"] or 0) for row in qs}
    labels, data = [], []
    for i in range(months):
        d = first_month + relativedelta(months=i)
        key = d.strftime("%Y-%m")
        labels.append(d.strftime("%b %Y"))
        data.append(by_month.get(key, 0.0))
    return {"labels": labels, "data": data}


def get_orders_by_status(tenant) -> dict:
    rows = (
        Order.all_objects.filter(tenant=tenant, is_deleted=False)
        .values("status")
        .annotate(total=Count("id"))
    )
    labels_map = dict(Order.Status.choices)
    labels, data = [], []
    for row in rows:
        labels.append(labels_map.get(row["status"], row["status"]))
        data.append(row["total"])
    return {"labels": labels, "data": data}


# ---------------------------------------------------------------------
# Dashboard — activité et alertes
# ---------------------------------------------------------------------
def get_recent_activity(tenant, limit: int = 5) -> dict:
    orders = (
        Order.all_objects.filter(tenant=tenant, is_deleted=False)
        .select_related("client")
        .order_by("-created_at")[:limit]
    )
    payments = (
        Payment.all_objects.filter(tenant=tenant, is_deleted=False)
        .select_related("order__client")
        .order_by("-payment_date", "-id")[:limit]
    )
    return {"recent_orders": orders, "recent_payments": payments}


def get_upcoming_deliveries(tenant, limit: int = 5):
    today = timezone.localdate()
    return (
        Order.all_objects.filter(
            tenant=tenant,
            is_deleted=False,
            delivery_date__gte=today,
        )
        .exclude(status__in=[Order.Status.DELIVERED, Order.Status.CANCELLED])
        .select_related("client")
        .order_by("delivery_date")[:limit]
    )


def get_low_stock_items(tenant, limit: int = 5):
    from django.db.models import F

    return (
        StockItem.all_objects.filter(
            tenant=tenant,
            is_deleted=False,
            quantity__lte=F("threshold_alert"),
        )
        .order_by("quantity")[:limit]
    )


# ---------------------------------------------------------------------
# Rapports (période personnalisée)
# ---------------------------------------------------------------------
def get_report_data(tenant, start_date: date, end_date: date) -> dict:
    payments_qs = Payment.all_objects.filter(
        tenant=tenant,
        is_deleted=False,
        payment_date__gte=start_date,
        payment_date__lte=end_date,
    )
    expenses_qs = Expense.all_objects.filter(
        tenant=tenant,
        is_deleted=False,
        expense_date__gte=start_date,
        expense_date__lte=end_date,
    )
    expenses = (
        expenses_qs.aggregate(s=Sum("amount"))["s"] or Decimal("0")
    )
    expenses_fabric = (
        expenses_qs.filter(category=Expense.Category.FABRIC)
        .aggregate(s=Sum("amount"))["s"]
        or Decimal("0")
    )
    expenses_other = expenses - expenses_fabric
    revenue = payments_qs.aggregate(s=Sum("amount"))["s"] or Decimal("0")
    sales_qs = ReadyToWearSale.all_objects.filter(
        tenant=tenant,
        is_deleted=False,
        sale_date__gte=start_date,
        sale_date__lte=end_date,
    )
    sales_revenue = sales_qs.aggregate(s=Sum("total_price"))["s"] or Decimal("0")
    revenue = revenue + sales_revenue
    expenses = expenses_qs.aggregate(s=Sum("amount"))["s"] or Decimal("0")
    profit = revenue - expenses

    orders_qs = Order.all_objects.filter(
        tenant=tenant,
        is_deleted=False,
        order_date__gte=start_date,
        order_date__lte=end_date,
    )
    orders_count = orders_qs.count()
    orders_total_amount = orders_qs.aggregate(s=Sum("total_amount"))["s"] or Decimal("0")

    # Commandes par statut
    by_status = list(
        orders_qs.values("status").annotate(total=Count("id")).order_by("status")
    )
    labels_map = dict(Order.Status.choices)
    orders_by_status = [
        {"label": labels_map.get(r["status"], r["status"]), "total": r["total"]}
        for r in by_status
    ]

    # Dépenses par catégorie
    by_category = list(
        expenses_qs.values("category").annotate(total=Sum("amount")).order_by("-total")
    )
    cat_labels = dict(Expense.Category.choices)
    expenses_by_category = [
        {"label": cat_labels.get(r["category"], r["category"]), "total": r["total"]}
        for r in by_category
    ]

    # Top employés (tâches terminées sur la période)
    employees_qs = (
        ProductionProgress.all_objects.filter(
            tenant=tenant,
            is_deleted=False,
            status=ProductionProgress.Status.DONE,
            completed_at__date__gte=start_date,
            completed_at__date__lte=end_date,
            assigned_employee__isnull=False,
        )
        .values("assigned_employee__id", "assigned_employee__first_name", "assigned_employee__last_name")
        .annotate(tasks=Count("id"))
        .order_by("-tasks")[:5]
    )
    top_employees = [
        {
            "name": f"{r['assigned_employee__first_name']} {r['assigned_employee__last_name']}".strip(),
            "tasks": r["tasks"],
        }
        for r in employees_qs
    ]

    return {
        "start_date": start_date,
        "end_date": end_date,
        "revenue": revenue,
        "expenses": expenses,
        "profit": profit,
        "orders_count": orders_count,
        "orders_total_amount": orders_total_amount,
        "orders_by_status": orders_by_status,
        "expenses_by_category": expenses_by_category,
        "top_employees": top_employees,
        "payments": list(payments_qs.select_related("order__client").order_by("-payment_date")),
        "expenses_list": list(expenses_qs.order_by("-expense_date")),
        "expenses_fabric": expenses_fabric,
        "expenses_other": expenses_other,
    }

def get_accounting_report(tenant, start_date, end_date) -> dict:
    """Rapport comptable détaillé : ventilation par catégorie + vue mensuelle."""

    from apps.payments.models import Expense, Payment
    from django.db.models.functions import TruncMonth

    # Recettes par méthode de paiement
    payments_by_method = (
        Payment.all_objects.filter(
            tenant=tenant, is_deleted=False,
            payment_date__range=(start_date, end_date),
        )
        .values("method")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    method_labels = dict(Payment.Method.choices)
    income_by_method = [
        {"label": method_labels.get(p["method"], p["method"]), "total": p["total"]}
        for p in payments_by_method
    ]

    # Dépenses par catégorie
    expenses_by_cat = (
        Expense.all_objects.filter(
            tenant=tenant, is_deleted=False,
            expense_date__range=(start_date, end_date),
        )
        .values("category")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    cat_labels = dict(Expense.Category.choices)
    expenses_by_category = [
        {"label": cat_labels.get(e["category"], e["category"]), "total": e["total"]}
        for e in expenses_by_cat
    ]

    # Vue mensuelle
    payments_by_month = (
        Payment.all_objects.filter(
            tenant=tenant, is_deleted=False,
            payment_date__range=(start_date, end_date),
        )
        .annotate(month=TruncMonth("payment_date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )
    expenses_by_month = (
        Expense.all_objects.filter(
            tenant=tenant, is_deleted=False,
            expense_date__range=(start_date, end_date),
        )
        .annotate(month=TruncMonth("expense_date"))
        .values("month")
        .annotate(total=Sum("amount"))
        .order_by("month")
    )

    # Fusion par mois
    monthly_map = {}
    for row in payments_by_month:
        key = row["month"].strftime("%Y-%m")
        monthly_map.setdefault(key, {"month": row["month"], "income": 0, "expenses": 0})
        monthly_map[key]["income"] = float(row["total"] or 0)
    for row in expenses_by_month:
        key = row["month"].strftime("%Y-%m")
        monthly_map.setdefault(key, {"month": row["month"], "income": 0, "expenses": 0})
        monthly_map[key]["expenses"] = float(row["total"] or 0)

    monthly = sorted(monthly_map.values(), key=lambda x: x["month"])
    for row in monthly:
        row["profit"] = row["income"] - row["expenses"]

    total_income = sum(r["income"] for r in monthly)
    total_expenses = sum(r["expenses"] for r in monthly)

    return {
        "start_date": start_date,
        "end_date": end_date,
        "income_by_method": income_by_method,
        "expenses_by_category": expenses_by_category,
        "monthly": monthly,
        "total_income": total_income,
        "total_expenses": total_expenses,
        "total_profit": total_income - total_expenses,
    }