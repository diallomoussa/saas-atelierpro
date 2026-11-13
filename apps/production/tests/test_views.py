"""Tests des vues production."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.orders.models import Order
from apps.production.models import ProductionProgress, ProductionStage
from apps.production.services import ensure_default_stages, ensure_progress_for_order
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier V Prod")
    owner = User.objects.create_user(email="o@v.prod", password="x", first_name="O", last_name="O", tenant=tenant, role=User.Role.OWNER)
    client = Client.objects.create(tenant=tenant, nom="X")
    order = Order.objects.create(tenant=tenant, client=client, reference="CMD-1", total_amount=Decimal("10000"), status=Order.Status.CONFIRMED)
    return tenant, owner, client, order


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.mark.django_db
def test_list_requires_login(client):
    response = client.get(reverse("production:list"))
    assert response.status_code == 302


@pytest.mark.django_db
def test_list_seeds_default_stages(logged, ctx):
    tenant, _, _, _ = ctx
    assert ProductionStage.all_objects.filter(tenant=tenant).count() == 0
    response = logged.get(reverse("production:list"))
    assert response.status_code == 200
    assert ProductionStage.all_objects.filter(tenant=tenant).count() == 5


@pytest.mark.django_db
def test_progress_start_action(logged, ctx):
    tenant, _, _, order = ctx
    ensure_default_stages(tenant)
    ensure_progress_for_order(order)
    prog = ProductionProgress.all_objects.filter(order=order).order_by("stage__order").first()

    response = logged.post(
        reverse("production:progress_action", args=[prog.pk, "start"])
    )
    assert response.status_code == 302
    prog.refresh_from_db()
    order.refresh_from_db()
    assert prog.status == ProductionProgress.Status.IN_PROGRESS
    assert order.status == Order.Status.IN_PRODUCTION


@pytest.mark.django_db
def test_progress_complete_all_sets_completed(logged, ctx):
    tenant, _, _, order = ctx
    ensure_default_stages(tenant)
    ensure_progress_for_order(order)
    progs = list(ProductionProgress.all_objects.filter(order=order).order_by("stage__order"))
    # démarre et termine chaque étape
    for p in progs:
        logged.post(reverse("production:progress_action", args=[p.pk, "start"]))
        logged.post(reverse("production:progress_action", args=[p.pk, "complete"]))
    order.refresh_from_db()
    assert order.status == Order.Status.COMPLETED


@pytest.mark.django_db
def test_stage_crud(logged, ctx):
    tenant, _, _, _ = ctx
    response = logged.post(
        reverse("production:stage_create"),
        {"name": "Repassage", "order": "10", "is_active": "on"},
    )
    assert response.status_code == 302
    s = ProductionStage.all_objects.get(tenant=tenant, name="Repassage")
    assert s.order == 10
    # mise à jour
    response = logged.post(
        reverse("production:stage_update", args=[s.pk]),
        {"name": "Repassage final", "order": "11", "is_active": "on"},
    )
    assert response.status_code == 302
    s.refresh_from_db()
    assert s.name == "Repassage final"