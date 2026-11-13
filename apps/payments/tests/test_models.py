from __future__ import annotations

from decimal import Decimal

import pytest

from apps.clients.models import Client
from apps.orders.models import Order, OrderItem
from apps.payments.models import Expense, Payment
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Pay")
    client = Client.objects.create(tenant=tenant, nom="X")
    order = Order.objects.create(tenant=tenant, client=client, reference="CMD-1", total_amount=Decimal("20000"))
    return tenant, client, order


@pytest.mark.django_db
def test_payment_inherits_tenant_from_order(ctx):
    tenant, _, order = ctx
    p = Payment.objects.create(order=order, amount=Decimal("5000"))
    assert p.tenant == tenant


@pytest.mark.django_db
def test_order_advance_amount(ctx):
    _, _, order = ctx
    Payment.objects.create(order=order, amount=Decimal("5000"))
    Payment.objects.create(order=order, amount=Decimal("7000"))
    order.refresh_from_db()
    assert order.advance_amount == Decimal("12000")
    assert order.balance_due == Decimal("8000")


@pytest.mark.django_db
def test_order_no_payment_balance(ctx):
    _, _, order = ctx
    assert order.advance_amount == Decimal("0")
    assert order.balance_due == Decimal("20000")


@pytest.mark.django_db
def test_expense_creation(ctx):
    tenant, _, _ = ctx
    e = Expense.objects.create(tenant=tenant, category=Expense.Category.FABRIC, amount=Decimal("3000"), description="Bazin")
    assert e.get_category_display() == "Tissu et matières"