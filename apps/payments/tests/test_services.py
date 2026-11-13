from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

import pytest

from apps.clients.models import Client
from apps.orders.models import Order
from apps.payments.models import Expense, Payment
from apps.payments.services import get_cash_journal, total_expenses, total_income
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Svc")
    client = Client.objects.create(tenant=tenant, nom="X")
    order = Order.objects.create(tenant=tenant, client=client, reference="CMD-1", total_amount=Decimal("50000"))
    Payment.objects.create(order=order, amount=Decimal("10000"))
    Payment.objects.create(order=order, amount=Decimal("5000"))
    Expense.objects.create(tenant=tenant, category="fabric", amount=Decimal("3000"), description="Tissu")
    return tenant


@pytest.mark.django_db
def test_cash_journal(ctx):
    today = date.today()
    entries = get_cash_journal(ctx, today - timedelta(days=1), today + timedelta(days=1))
    assert len(entries) == 3
    assert entries[-1]["balance"] == Decimal("12000")  # 10000 + 5000 - 3000


@pytest.mark.django_db
def test_total_income(ctx):
    today = date.today()
    assert total_income(ctx, today - timedelta(days=1), today + timedelta(days=1)) == Decimal("15000")


@pytest.mark.django_db
def test_total_expenses(ctx):
    today = date.today()
    assert total_expenses(ctx, today - timedelta(days=1), today + timedelta(days=1)) == Decimal("3000")