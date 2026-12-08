from __future__ import annotations
from decimal import Decimal
import pytest
from apps.catalog.models import ReadyToWearItem, ReadyToWearSale, ReadyToWearSaleLine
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
def test_sale_with_lines(ctx):
    tenant, item, client = ctx
    sale = ReadyToWearSale.all_objects.create(
        tenant=tenant, reference="VTP-2026-0001", client=client,
    )
    ReadyToWearSaleLine.all_objects.create(
        tenant=tenant, sale=sale, item=item, quantity=2, unit_price=Decimal("25000"),
    )
    sale.recalculate_total()
    assert sale.total_price == Decimal("50000")
    assert sale.get_lines().count() == 1


@pytest.mark.django_db
def test_sale_total_with_multiple_lines(ctx):
    tenant, item, _ = ctx
    sale = ReadyToWearSale.all_objects.create(
        tenant=tenant, reference="VTP-2026-0002",
    )
    ReadyToWearSaleLine.all_objects.create(
        tenant=tenant, sale=sale, item=item, quantity=2, unit_price=Decimal("25000"),
    )
    ReadyToWearSaleLine.all_objects.create(
        tenant=tenant, sale=sale, item=item, quantity=1, unit_price=Decimal("30000"),
    )
    sale.recalculate_total()
    assert sale.total_price == Decimal("80000")


@pytest.mark.django_db
def test_sale_client_display(ctx):
    tenant, item, client = ctx
    sale = ReadyToWearSale.all_objects.create(
        tenant=tenant, reference="VTP-2026-0003", client=client,
    )
    assert sale.client_display == "Fatou Diallo"

    sale2 = ReadyToWearSale.all_objects.create(
        tenant=tenant, reference="VTP-2026-0004",
    )
    assert sale2.client_display == "Vente comptoir"