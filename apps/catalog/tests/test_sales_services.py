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
def test_generate_sale_reference_first(ctx):
    tenant, _ = ctx
    ref = generate_sale_reference(tenant)
    import datetime
    year = datetime.date.today().year
    assert ref == f"VTP-{year}-0001"


@pytest.mark.django_db
def test_generate_sale_reference_increments(ctx):
    tenant, item = ctx
    record_sale(item=item, quantity=1, unit_price=Decimal("25000"), payment_method="cash")
    ref = generate_sale_reference(tenant)
    import datetime
    year = datetime.date.today().year
    assert ref == f"VTP-{year}-0002"


@pytest.mark.django_db
def test_record_sale_creates(ctx):
    tenant, item = ctx
    sale = record_sale(
        item=item, quantity=2, unit_price=Decimal("20000"),
        payment_method="cash",
    )
    assert sale.total_price == Decimal("40000")
    assert sale.tenant == tenant
    assert ReadyToWearSale.all_objects.filter(tenant=tenant).count() == 1


@pytest.mark.django_db
def test_record_sale_rejects_zero_quantity(ctx):
    _, item = ctx
    with pytest.raises(ValueError, match="quantité"):
        record_sale(item=item, quantity=0, unit_price=Decimal("1000"), payment_method="cash")