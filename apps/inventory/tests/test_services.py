from __future__ import annotations

from decimal import Decimal

import pytest

from apps.inventory.models import StockItem, StockMovement
from apps.inventory.services import low_stock_items, record_movement
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Svc Inv")
    item = StockItem.objects.create(tenant=tenant, name="Bazin", quantity=Decimal("0"), threshold_alert=Decimal("2"))
    return tenant, item


@pytest.mark.django_db
def test_record_in_movement(ctx):
    tenant, item = ctx
    record_movement(stock_item=item, movement_type="in", quantity=Decimal("10"))
    item.refresh_from_db()
    assert item.quantity == Decimal("10")
    assert StockMovement.all_objects.filter(stock_item=item).count() == 1


@pytest.mark.django_db
def test_record_out_movement(ctx):
    tenant, item = ctx
    record_movement(stock_item=item, movement_type="in", quantity=Decimal("10"))
    record_movement(stock_item=item, movement_type="out", quantity=Decimal("3"))
    item.refresh_from_db()
    assert item.quantity == Decimal("7")


@pytest.mark.django_db
def test_out_insufficient_raises(ctx):
    _, item = ctx
    record_movement(stock_item=item, movement_type="in", quantity=Decimal("2"))
    with pytest.raises(ValueError):
        record_movement(stock_item=item, movement_type="out", quantity=Decimal("5"))


@pytest.mark.django_db
def test_low_stock_items(ctx):
    tenant, item = ctx
    record_movement(stock_item=item, movement_type="in", quantity=Decimal("1"))
    assert item in low_stock_items(tenant)
    record_movement(stock_item=item, movement_type="in", quantity=Decimal("5"))
    assert item not in low_stock_items(tenant)