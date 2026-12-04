from __future__ import annotations
from decimal import Decimal
import pytest
from apps.accounts.models import User
from apps.catalog.models import ReadyToWearItem, ReadyToWearSale
from apps.clients.models import Client
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Ventes")
    item = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Boubou Test",
        price=Decimal("25000"), category="boubou",
    )
    client = Client.objects.create(tenant=tenant, nom="Diallo", prenom="Fatou")
    return tenant, item, client


@pytest.mark.django_db
def test_sale_inherits_tenant_from_item(ctx):
    tenant, item, _ = ctx
    sale = ReadyToWearSale.all_objects.create(
        reference="VTP-2026-0001", item=item,
        quantity=2, unit_price=Decimal("25000"),
    )
    assert sale.tenant == tenant
    assert sale.total_price == Decimal("50000")


@pytest.mark.django_db
def test_sale_total_auto_calculated(ctx):
    _, item, _ = ctx
    sale = ReadyToWearSale.all_objects.create(
        reference="VTP-2026-0002", item=item,
        quantity=3, unit_price=Decimal("20000"),
    )
    assert sale.total_price == Decimal("60000")


@pytest.mark.django_db
def test_sale_with_client(ctx):
    _, item, client = ctx
    sale = ReadyToWearSale.all_objects.create(
        reference="VTP-2026-0003", item=item,
        quantity=1, unit_price=Decimal("25000"), client=client,
    )
    assert sale.client_display == "Fatou Diallo"


@pytest.mark.django_db
def test_sale_without_client(ctx):
    _, item, _ = ctx
    sale = ReadyToWearSale.all_objects.create(
        reference="VTP-2026-0004", item=item,
        quantity=1, unit_price=Decimal("25000"),
    )
    assert sale.client_display == "Vente comptoir"