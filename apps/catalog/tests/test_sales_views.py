from __future__ import annotations
from decimal import Decimal
import pytest
from django.urls import reverse
from apps.accounts.models import User
from apps.catalog.models import ReadyToWearItem, ReadyToWearSale
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier V Ventes")
    owner = User.objects.create_user(
        email="o@v.sales", password="x",
        first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    item = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Boubou Vente",
        price=Decimal("25000"),
    )
    return tenant, owner, item


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.mark.django_db
def test_sale_list_requires_login(client):
    assert client.get(reverse("catalog:sale_list")).status_code == 302


@pytest.mark.django_db
def test_sale_create_view(logged, ctx):
    _, _, item = ctx
    response = logged.post(
        reverse("catalog:sale_create", args=[item.pk]),
        {"quantity": "2", "unit_price": "20000", "payment_method": "cash", "client": "", "notes": ""},
    )
    assert response.status_code == 302
    sale = ReadyToWearSale.all_objects.get()
    assert sale.quantity == 2
    assert sale.unit_price == Decimal("20000")
    assert sale.total_price == Decimal("40000")


@pytest.mark.django_db
def test_sale_detail_view(logged, ctx):
    tenant, _, item = ctx
    sale = ReadyToWearSale.all_objects.create(
        tenant=tenant, reference="VTP-2026-0001", item=item,
        quantity=1, unit_price=Decimal("25000"),
    )
    response = logged.get(reverse("catalog:sale_detail", args=[sale.pk]))
    assert response.status_code == 200
    assert sale.reference in response.content.decode()


@pytest.mark.django_db
def test_sale_receipt_pdf(logged, ctx):
    tenant, _, item = ctx
    sale = ReadyToWearSale.all_objects.create(
        tenant=tenant, reference="VTP-2026-0002", item=item,
        quantity=1, unit_price=Decimal("25000"),
    )
    response = logged.get(reverse("catalog:sale_receipt", args=[sale.pk]))
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert response.content[:4] == b"%PDF"


@pytest.mark.django_db
def test_sale_isolation_between_tenants(client):
    t1 = Tenant.objects.create(name="A")
    t2 = Tenant.objects.create(name="B")
    o1 = User.objects.create_user(email="a@a.vs", password="x", first_name="A", last_name="A", tenant=t1, role=User.Role.OWNER)
    item_b = ReadyToWearItem.all_objects.create(tenant=t2, name="Boubou B", price=Decimal("10000"))
    sale_b = ReadyToWearSale.all_objects.create(tenant=t2, reference="VTP-B", item=item_b, quantity=1, unit_price=Decimal("10000"))

    client.force_login(o1)
    response = client.get(reverse("catalog:sale_detail", args=[sale_b.pk]))
    assert response.status_code == 404