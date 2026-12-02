"""Tests du calcul de paie."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
from apps.employees.models import PayrollLine
import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.clients.models import Client
from apps.employees.models import (
    Employee,
    EmployeeGarmentRate,
    EmployeePayment,
    PayrollPeriod,
)
from apps.employees.services import (
    close_payroll_period,
    compute_payroll_line,
)
from apps.measurements.models import GarmentType, Measurement
from apps.orders.models import Order, OrderItem
from apps.production.models import ProductionProgress, ProductionStage
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Paie")
    owner = User.objects.create_user(
        email="paie@test.fr", password="x", first_name="P", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    period = PayrollPeriod.all_objects.create(
        tenant=tenant,
        label="Novembre 2026",
        start_date=date(2026, 11, 1),
        end_date=date(2026, 11, 30),
    )
    return tenant, owner, period


@pytest.mark.django_db
def test_compute_monthly_full_salary(ctx):
    tenant, _, period = ctx
    emp = Employee.all_objects.create(
        tenant=tenant, first_name="Awa", last_name="Kone",
        salary_type="monthly", monthly_salary=Decimal("50000"),
    )
    line = compute_payroll_line(emp, period)
    assert line.base_amount == Decimal("50000")
    assert line.net_due == Decimal("50000")
    assert line.balance == Decimal("50000")


@pytest.mark.django_db
def test_compute_with_advance_and_deduction(ctx):
    tenant, _, period = ctx
    emp = Employee.all_objects.create(
        tenant=tenant, first_name="Awa", last_name="Kone",
        salary_type="monthly", monthly_salary=Decimal("50000"),
    )
    EmployeePayment.all_objects.create(
        tenant=tenant, employee=emp, amount=Decimal("10000"),
        payment_type="advance", payment_date=date(2026, 11, 10),
    )
    EmployeePayment.all_objects.create(
        tenant=tenant, employee=emp, amount=Decimal("5000"),
        payment_type="deduction", payment_date=date(2026, 11, 15),
    )
    line = compute_payroll_line(emp, period)
    assert line.base_amount == Decimal("50000")
    assert line.advances == Decimal("10000")
    assert line.deductions == Decimal("5000")
    assert line.net_due == Decimal("35000")


@pytest.mark.django_db
def test_compute_per_complete_no_order(ctx):
    tenant, _, period = ctx
    emp = Employee.all_objects.create(
        tenant=tenant, first_name="Awa", last_name="Kone",
        salary_type="per_complete", price_per_complet=Decimal("2000"),
    )
    line = compute_payroll_line(emp, period)
    assert line.base_amount == Decimal("0")


@pytest.mark.django_db
def test_compute_per_complete_with_one_order(ctx):
    tenant, owner, period = ctx
    emp = Employee.all_objects.create(
        tenant=tenant, first_name="Awa", last_name="Kone",
        salary_type="per_complete", price_per_complet=Decimal("2000"),
    )
    client = Client.all_objects.create(tenant=tenant, nom="X")
    gt = GarmentType.all_objects.create(tenant=tenant, name="Chemise")
    # ✱ Un OrderItem DOIT avoir un Measurement pour que la paie à la pièce
    # puisse déterminer le type de vêtement et le tarif.
    measurement = Measurement.all_objects.create(
        tenant=tenant, client=client, garment_type=gt, version=1,
    )
    order = Order.all_objects.create(
        tenant=tenant, client=client, reference="CMD-TEST",
        status=Order.Status.COMPLETED,
    )
    OrderItem.all_objects.create(
        tenant=tenant, order=order, description="Chemise", quantity=2,
        unit_price=Decimal("5000"), measurement=measurement,
    )
    stage = ProductionStage.all_objects.create(tenant=tenant, name="Couture", order=1)
    ProductionProgress.all_objects.create(
        tenant=tenant, order=order, stage=stage,
        status=ProductionProgress.Status.DONE,
        assigned_employee=emp,
        completed_at=timezone.make_aware(timezone.datetime(2026, 11, 15, 10, 0)),
    )
    line = compute_payroll_line(emp, period)
    # 2 chemises × 2000 = 4000
    assert line.base_amount == Decimal("4000")

@pytest.mark.django_db
def test_compute_per_complete_with_specific_rate(ctx):
    tenant, owner, period = ctx
    emp = Employee.all_objects.create(
        tenant=tenant, first_name="Awa", last_name="Kone",
        salary_type="per_complete", price_per_complet=Decimal("2000"),
    )
    client = Client.all_objects.create(tenant=tenant, nom="X")
    gt = GarmentType.all_objects.create(tenant=tenant, name="Boubou")
    EmployeeGarmentRate.all_objects.create(
        tenant=tenant, employee=emp, garment_type=gt, rate=Decimal("5000"),
    )
    measurement = Measurement.all_objects.create(
        tenant=tenant, client=client, garment_type=gt, version=1,
    )
    order = Order.all_objects.create(
        tenant=tenant, client=client, reference="CMD-TEST",
        status=Order.Status.COMPLETED,
    )
    OrderItem.all_objects.create(
        tenant=tenant, order=order, description="Boubou", quantity=1,
        unit_price=Decimal("10000"), measurement=measurement,
    )
    stage = ProductionStage.all_objects.create(tenant=tenant, name="Couture", order=1)
    ProductionProgress.all_objects.create(
        tenant=tenant, order=order, stage=stage,
        status=ProductionProgress.Status.DONE,
        assigned_employee=emp,
        completed_at=timezone.make_aware(timezone.datetime(2026, 11, 15, 10, 0)),
    )
    line = compute_payroll_line(emp, period)
    # 1 boubou × 5000 (tarif spécifique) = 5000
    assert line.base_amount == Decimal("5000")

@pytest.mark.django_db
def test_close_period_freezes_lines(ctx):

    tenant, owner, period = ctx
    emp = Employee.all_objects.create(
        tenant=tenant, first_name="Awa", last_name="Kone",
        salary_type="monthly", monthly_salary=Decimal("50000"),
    )
    count = close_payroll_period(period, owner)
    assert count == 1
    period.refresh_from_db()
    assert period.is_closed is True
    # ✱ `period.lines` utilise TenantManager (hors contexte → vide).
    # On interroge via all_objects pour vérifier les lignes réellement créées.
    lines = PayrollLine.all_objects.filter(period=period)
    assert lines.count() == 1
    assert lines.first().base_amount == Decimal("50000")

@pytest.mark.django_db
def test_close_period_twice_raises(ctx):
    tenant, owner, period = ctx
    emp = Employee.all_objects.create(
        tenant=tenant, first_name="Awa", last_name="Kone",
        salary_type="monthly", monthly_salary=Decimal("50000"),
    )
    close_payroll_period(period, owner)
    with pytest.raises(ValueError):
        close_payroll_period(period, owner)


@pytest.mark.django_db
def test_close_ignores_employee_without_pay_config(ctx):
    tenant, owner, period = ctx
    # Employé actif mais sans salaire configuré
    Employee.all_objects.create(
        tenant=tenant, first_name="Sans", last_name="Config",
        salary_type="monthly", monthly_salary=None,
    )
    count = close_payroll_period(period, owner)
    assert count == 0
    assert period.lines.count() == 0