from __future__ import annotations

from decimal import Decimal

import pytest

from apps.inventory.models import StockItem, StockMovement
from apps.tenants.models import Tenant


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(name="Atelier Inv")


@pytest.mark.django_db
def test_stock_item_low(tenant):
    item = StockItem.objects.create(tenant=tenant, name="Bazin", quantity=Decimal("1.5"), threshold_alert=Decimal("2"))
    assert item.is_low_stock is True
    item.quantity = Decimal("5")
    assert item.is_low_stock is False


@pytest.mark.django_db
def test_movement_inherits_tenant(tenant):
    item = StockItem.objects.create(tenant=tenant, name="Fil")
    m = StockMovement.objects.create(stock_item=item, movement_type="in", quantity=Decimal("10"))
    assert m.tenant == tenant