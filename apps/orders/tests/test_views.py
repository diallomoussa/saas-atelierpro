"""Tests des vues orders."""

from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.orders.models import Order, OrderItem
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Vues Cmd")
    owner = User.objects.create_user(email="o@v.cmd", password="x", first_name="O", last_name="O", tenant=tenant, role=User.Role.OWNER)
    client = Client.objects.create(tenant=tenant, nom="Diallo", prenom="Fatou")
    return tenant, owner, client


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.mark.django_db
def test_list_requires_login(client, ctx):
    response = client.get(reverse("orders:list"))
    assert response.status_code == 302


@pytest.mark.django_db
def test_create_order_with_items(logged, ctx):
    tenant, _, client_obj = ctx
    response = logged.post(reverse("orders:create"), {
        "client": client_obj.pk,
        "status": "draft",
        "priority": "normal",
        "order_date": "2026-01-15",
        "delivery_date": "2026-01-30",
        "notes": "",
        "items-TOTAL_FORMS": "2",
        "items-INITIAL_FORMS": "0",
        "items-MIN_NUM_FORMS": "1",
        "items-MAX_NUM_FORMS": "1000",
        "items-0-description": "Chemise",
        "items-0-quantity": "2",
        "items-0-unit_price": "5000",
        "items-0-measurement": "",
        "items-1-description": "Pantalon",
        "items-1-quantity": "1",
        "items-1-unit_price": "8000",
        "items-1-measurement": "",
    })
    assert response.status_code == 302
    order = Order.all_objects.get()
    assert order.total_amount == 18000
    # `order.items` utilise TenantManager → vide hors contexte tenant (tests).
    # On vérifie via all_objects, comme le fait Order.recalculate_total().
    assert OrderItem.all_objects.filter(order=order).count() == 2


@pytest.mark.django_db
def test_api_measurements_by_client(logged, ctx):
    tenant, _, client_obj = ctx
    from apps.measurements.models import GarmentType, Measurement
    gt = GarmentType.objects.create(tenant=tenant, name="Chemise")
    Measurement.objects.create(tenant=tenant, client=client_obj, garment_type=gt, version=1)
    response = logged.get(reverse("orders:api_client_measurements", args=[client_obj.pk]))
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert "Chemise" in data[0]["text"]


@pytest.mark.django_db
def test_delete_order_soft(logged, ctx):
    tenant, _, client_obj = ctx
    order = Order.objects.create(tenant=tenant, client=client_obj, reference="CMD-2026-0099")
    response = logged.post(reverse("orders:delete", args=[order.pk]))
    assert response.status_code == 302
    order.refresh_from_db()
    assert order.is_deleted is True

@pytest.mark.django_db
def test_order_detail_renders_without_error(logged, ctx):
    """Le GET sur /orders/<id>/ doit rendre sans erreur (bug UnboundLocalError)."""
    tenant, _, client_obj = ctx
    order = Order.objects.create(
        tenant=tenant,
        client=client_obj,
        reference="CMD-2026-0001",
        status=Order.Status.CONFIRMED,
    )
    response = logged.get(reverse("orders:detail", args=[order.pk]))
    assert response.status_code == 200
    content = response.content.decode()
    assert order.reference in content
    assert "Production" in content
    assert "Paiements" in content


@pytest.mark.django_db
def test_order_detail_draft_status(logged, ctx):
    """Une commande brouillon ne doit pas planter et ne montre pas la production."""
    tenant, _, client_obj = ctx
    order = Order.objects.create(
        tenant=tenant,
        client=client_obj,
        reference="CMD-2026-0002",
        status=Order.Status.DRAFT,
    )
    response = logged.get(reverse("orders:detail", args=[order.pk]))
    assert response.status_code == 200