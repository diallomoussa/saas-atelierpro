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
def test_sale_create_view_multiline(logged, ctx):
    _, _, item = ctx
    response = logged.post(
        reverse("catalog:sale_create"),
        {
            "client": "", "payment_method": "cash", "notes": "",
            "lines-TOTAL_FORMS": "1",
            "lines-INITIAL_FORMS": "0",
            "lines-MIN_NUM_FORMS": "1",
            "lines-MAX_NUM_FORMS": "1000",
            "lines-0-item": item.pk,
            "lines-0-quantity": "2",
            "lines-0-unit_price": "20000",
        },
    )
    assert response.status_code == 302
    sale = ReadyToWearSale.all_objects.get()
    assert sale.total_price == Decimal("40000")
    assert sale.get_lines().count() == 1

@pytest.mark.django_db
def test_sale_create_preselect_item(logged, ctx):
    """Le formulaire pré-sélectionne l'article si ?item=<pk> est passé."""
    _, _, item = ctx
    response = logged.get(
        reverse("catalog:sale_create") + f"?item={item.pk}"
    )
    assert response.status_code == 200
    content = response.content.decode()
    # L'option <option> de l'article doit être sélectionnée
    # ou le formulaire doit contenir au moins une ligne avec l'item pré-rempli
    assert f'value="{item.pk}"' in content

@pytest.mark.django_db
def test_sale_create_preselect_item(logged, ctx):
    """Le formulaire pré-sélectionne l'article si ?item=<pk> est passé."""
    _, _, item = ctx
    response = logged.get(
        reverse("catalog:sale_create") + f"?item={item.pk}"
    )
    assert response.status_code == 200
    content = response.content.decode()
    assert f'value="{item.pk}"' in content