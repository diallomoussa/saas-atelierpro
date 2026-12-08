from __future__ import annotations
from decimal import Decimal
import pytest
from apps.accounts.models import User
from apps.catalog.models import ReadyToWearItem, ReadyToWearSale
from apps.catalog.services import record_sale
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Multi")
    owner = User.objects.create_user(
        email="o@multi.test", password="x",
        first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    item1 = ReadyToWearItem.all_objects.create(tenant=tenant, name="Article 1", price=Decimal("10000"))
    item2 = ReadyToWearItem.all_objects.create(tenant=tenant, name="Article 2", price=Decimal("20000"))
    return tenant, owner, item1, item2


@pytest.mark.django_db
def test_multiline_sale_decrements_each_stock(ctx):
    tenant, owner, item1, item2 = ctx
    item1.stock_quantity = 10
    item1.save()
    item2.stock_quantity = 5
    item2.save()

    sale = record_sale(
        tenant=tenant,
        lines=[
            {"item": item1, "quantity": 3, "unit_price": Decimal("10000")},
            {"item": item2, "quantity": 2, "unit_price": Decimal("20000")},
        ],
        payment_method="cash",
        sold_by=owner,
    )

    item1.refresh_from_db()
    item2.refresh_from_db()
    assert item1.stock_quantity == 7
    assert item2.stock_quantity == 3
    assert sale.total_price == Decimal("70000")


@pytest.mark.django_db
def test_multiline_sale_isolation(ctx):
    """Une vente ne peut pas inclure un article d'un autre tenant."""
    tenant, _, item1, _ = ctx
    other_tenant = Tenant.objects.create(name="Autre")
    other_item = ReadyToWearItem.all_objects.create(
        tenant=other_tenant, name="Autre article", price=Decimal("5000")
    )

    with pytest.raises(ValueError, match="n'appartient pas"):
        record_sale(
            tenant=tenant,
            lines=[{"item": other_item, "quantity": 1, "unit_price": Decimal("5000")}],
            payment_method="cash",
        )