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