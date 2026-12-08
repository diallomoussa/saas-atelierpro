from __future__ import annotations
from decimal import Decimal
import pytest
from apps.catalog.models import ReadyToWearItem, ReadyToWearSale
from apps.catalog.services import generate_sale_reference, record_sale
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Svc Ventes")
    item = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Boubou Test",
        price=Decimal("25000"),
    )
    return tenant, item


@pytest.mark.django_db
def test_record_sale_multiline(ctx):
    tenant, item = ctx
    sale = record_sale(
        tenant=tenant,
        lines=[
            {"item": item, "quantity": 2, "unit_price": Decimal("20000")},
            {"item": item, "quantity": 1, "unit_price": Decimal("25000")},
        ],
        payment_method="cash",
    )
    assert sale.total_price == Decimal("65000")
    assert sale.get_lines().count() == 2
    assert sale.tenant == tenant


@pytest.mark.django_db
def test_record_sale_rejects_empty(ctx):
    tenant, _ = ctx
    with pytest.raises(ValueError, match="Au moins un article"):
        record_sale(
            tenant=tenant, lines=[], payment_method="cash",
        )