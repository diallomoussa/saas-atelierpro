from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.clients.models import Client
from apps.dashboard.services import (
    get_dashboard_kpis,
    get_orders_by_status,
    get_report_data,
    get_sales_chart,
)
from apps.orders.models import Order
from apps.payments.models import Expense, Payment
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier KPI")
    client = Client.objects.create(tenant=tenant, nom="X")
    today = timezone.localdate()
    o1 = Order.objects.create(tenant=tenant, client=client, reference="CMD-1", total_amount=Decimal("10000"), status=Order.Status.CONFIRMED, delivery_date=today - timedelta(days=2))
    o2 = Order.objects.create(tenant=tenant, client=client, reference="CMD-2", total_amount=Decimal("5000"), status=Order.Status.DELIVERED)
    Payment.objects.create(order=o1, amount=Decimal("3000"))
    Expense.objects.create(tenant=tenant, category="fabric", amount=Decimal("1000"), description="Tissu")
    return tenant


@pytest.mark.django_db
def test_kpis_basic(ctx):
    k = get_dashboard_kpis(ctx)
    assert k["total_orders"] == 2
    assert k["revenue_month"] == Decimal("3000")
    assert k["expenses_month"] == Decimal("1000")
    assert k["profit_month"] == Decimal("2000")
    assert k["overdue"] == 1  # o1 en retard


@pytest.mark.django_db
def test_orders_by_status(ctx):
    s = get_orders_by_status(ctx)
    labels = dict(zip(s["labels"], s["data"]))
    assert labels.get("Confirmée") == 1
    assert labels.get("Livrée") == 1


@pytest.mark.django_db
def test_sales_chart_length(ctx):
    c = get_sales_chart(ctx, months=6)
    assert len(c["labels"]) == 6
    assert len(c["data"]) == 6
    assert c["data"][-1] == 3000.0  # mois courant


@pytest.mark.django_db
def test_report_data(ctx):
    today = date.today()
    r = get_report_data(ctx, today - timedelta(days=30), today)
    assert r["revenue"] == Decimal("3000")
    assert r["expenses"] == Decimal("1000")
    assert r["profit"] == Decimal("2000")

# ----------------------------------------------------------------------
# Décomposition des dépenses (P.9b)
# ----------------------------------------------------------------------
@pytest.fixture
def fresh_tenant(db):
    """Tenant isolé sans données préexistantes (pour les tests de décomposition)."""
    from apps.tenants.models import Tenant
    return Tenant.objects.create(name="Tenant Frais")


@pytest.mark.django_db
def test_kpis_decompose_expenses(fresh_tenant):
    """Les KPI décomposent les dépenses en tissus + autres."""
    from decimal import Decimal

    from apps.dashboard.services import get_dashboard_kpis
    from apps.payments.models import Expense
    from django.utils import timezone

    tenant = fresh_tenant
    today = timezone.localdate()

    Expense.all_objects.create(
        tenant=tenant, category=Expense.Category.FABRIC,
        amount=Decimal("25000"), description="Bazin",
        expense_date=today,
    )
    Expense.all_objects.create(
        tenant=tenant, category=Expense.Category.RENT,
        amount=Decimal("50000"), description="Loyer",
        expense_date=today,
    )

    kpis = get_dashboard_kpis(tenant)
    assert kpis["expenses_month"] == Decimal("75000")
    assert kpis["expenses_fabric_month"] == Decimal("25000")
    assert kpis["expenses_other_month"] == Decimal("50000")


@pytest.mark.django_db
def test_report_decompose_expenses(fresh_tenant):
    """get_report_data décompose les dépenses."""
    from datetime import timedelta
    from decimal import Decimal

    from apps.dashboard.services import get_report_data
    from apps.payments.models import Expense
    from django.utils import timezone

    tenant = fresh_tenant
    today = timezone.localdate()

    Expense.all_objects.create(
        tenant=tenant, category=Expense.Category.FABRIC,
        amount=Decimal("30000"), description="Tissu",
        expense_date=today,
    )
    Expense.all_objects.create(
        tenant=tenant, category=Expense.Category.SALARY,
        amount=Decimal("40000"), description="Salaire",
        expense_date=today,
    )

    data = get_report_data(tenant, today - timedelta(days=1), today + timedelta(days=1))
    assert data["expenses"] == Decimal("70000")
    assert data["expenses_fabric"] == Decimal("30000")
    assert data["expenses_other"] == Decimal("40000")


@pytest.mark.django_db
def test_kpis_profit_unchanged(fresh_tenant):
    """La marge brute reste CA − Dépenses totales."""
    from decimal import Decimal

    from apps.dashboard.services import get_dashboard_kpis
    from apps.payments.models import Expense, Payment
    from apps.clients.models import Client
    from apps.orders.models import Order
    from django.utils import timezone

    tenant = fresh_tenant
    today = timezone.localdate()
    client = Client.all_objects.create(tenant=tenant, nom="X")
    order = Order.all_objects.create(
        tenant=tenant, client=client, reference="FRESH-CMD-1",
        total_amount=Decimal("100000"), status=Order.Status.DELIVERED,
    )
    Payment.all_objects.create(order=order, amount=Decimal("80000"))
    Expense.all_objects.create(
        tenant=tenant, category=Expense.Category.FABRIC,
        amount=Decimal("30000"), description="Tissus", expense_date=today,
    )

    kpis = get_dashboard_kpis(tenant)
    assert kpis["revenue_month"] == Decimal("80000")
    assert kpis["expenses_month"] == Decimal("30000")
    assert kpis["profit_month"] == Decimal("50000")  # 80 000 - 30 000


@pytest.mark.django_db
def test_kpis_no_expenses(fresh_tenant):
    """Sans dépenses, les sous-totaux sont à 0."""
    from decimal import Decimal

    from apps.dashboard.services import get_dashboard_kpis

    kpis = get_dashboard_kpis(fresh_tenant)
    assert kpis["expenses_month"] == Decimal("0")
    assert kpis["expenses_fabric_month"] == Decimal("0")
    assert kpis["expenses_other_month"] == Decimal("0")