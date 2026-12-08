from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.catalog.models import ReadyToWearItem
from apps.catalog.services import record_sale
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Export Sales")
    owner = User.objects.create_user(
        email="exp@sales.test", password="x",
        first_name="E", last_name="S",
        tenant=tenant, role=User.Role.OWNER,
    )
    item = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Boubou", price=Decimal("25000"),
    )
    record_sale(
        tenant=tenant,
        lines=[{"item": item, "quantity": 2, "unit_price": Decimal("25000")}],
        payment_method="cash",
        sold_by=owner,
    )
    return tenant, owner


@pytest.mark.django_db
def test_export_sales_csv(client, ctx):
    _, owner = ctx
    client.force_login(owner)
    response = client.get(reverse("catalog:sale_export"))
    assert response.status_code == 200
    assert "text/csv" in response["Content-Type"]
    content = response.content.decode("utf-8-sig")
    assert "VTP-" in content
    assert "Boubou" in content
    assert "50000" in content