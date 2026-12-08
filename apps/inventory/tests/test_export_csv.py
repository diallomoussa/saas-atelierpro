from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.inventory.models import StockItem
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Export Inv")
    owner = User.objects.create_user(
        email="exp@inv.test", password="x",
        first_name="E", last_name="I",
        tenant=tenant, role=User.Role.OWNER,
    )
    StockItem.objects.create(
        tenant=tenant, name="Bazin riche",
        quantity=Decimal("10"), threshold_alert=Decimal("5"),
    )
    return tenant, owner


@pytest.mark.django_db
def test_export_stock_csv(client, ctx):
    _, owner = ctx
    client.force_login(owner)
    response = client.get(reverse("inventory:export_csv"))
    assert response.status_code == 200
    assert "text/csv" in response["Content-Type"]
    content = response.content.decode("utf-8-sig")
    assert "Bazin riche" in content
    assert "10" in content