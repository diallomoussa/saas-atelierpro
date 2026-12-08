from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.orders.models import Order
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Export Orders")
    owner = User.objects.create_user(
        email="exp@orders.test", password="x",
        first_name="E", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    c = Client.objects.create(tenant=tenant, nom="Diallo", prenom="Fatou")
    Order.objects.create(
        tenant=tenant, client=c, reference="CMD-TEST-0001",
        total_amount=Decimal("15000"), status=Order.Status.CONFIRMED,
    )
    return tenant, owner


@pytest.mark.django_db
def test_export_orders_csv(client, ctx):
    _, owner = ctx
    client.force_login(owner)
    response = client.get(reverse("orders:export_csv"))
    assert response.status_code == 200
    assert "text/csv" in response["Content-Type"]
    content = response.content.decode("utf-8-sig")
    assert "CMD-TEST-0001" in content
    assert "15000" in content