"""Tests des modèles orders."""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.clients.models import Client
from apps.orders.models import Order, OrderItem
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Cmd")
    client = Client.objects.create(tenant=tenant, nom="Diallo", prenom="Fatou")
    order = Order.objects.create(
        tenant=tenant, client=client, reference="CMD-2026-0001",
        order_date="2026-01-15",
    )
    return tenant, client, order


@pytest.mark.django_db
def test_order_recalculate_total(ctx):
    _, _, order = ctx
    OrderItem.objects.create(tenant=order.tenant, order=order, description="Chemise", quantity=2, unit_price=Decimal("5000"))
    OrderItem.objects.create(tenant=order.tenant, order=order, description="Pantalon", quantity=1, unit_price=Decimal("8000"))
    order.recalculate_total()
    order.refresh_from_db()
    assert order.total_amount == Decimal("18000")


@pytest.mark.django_db
def test_order_is_overdue(ctx):
    _, _, order = ctx
    from django.utils import timezone
    from datetime import timedelta
    order.delivery_date = timezone.localdate() - timedelta(days=1)
    order.status = Order.Status.CONFIRMED
    assert order.is_overdue is True
    order.status = Order.Status.DELIVERED
    assert order.is_overdue is False


@pytest.mark.django_db
def test_order_item_line_total(ctx):
    _, _, order = ctx
    item = OrderItem(quantity=3, unit_price=Decimal("2500"))
    assert item.line_total == Decimal("7500")