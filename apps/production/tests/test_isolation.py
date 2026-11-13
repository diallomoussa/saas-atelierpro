"""Tests d'isolation multi-tenant sur la production."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.test import Client as HttpClient
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.orders.models import Order
from apps.production.models import ProductionProgress, ProductionStage
from apps.production.services import ensure_default_stages, ensure_progress_for_order
from apps.tenants.models import Tenant


@pytest.fixture
def setup_two(db):
    t1 = Tenant.objects.create(name="A")
    t2 = Tenant.objects.create(name="B")
    o1 = User.objects.create_user(email="a@a.pr", password="x", first_name="A", last_name="A", tenant=t1, role=User.Role.OWNER)
    c1 = Client.objects.create(tenant=t1, nom="CA")
    c2 = Client.objects.create(tenant=t2, nom="CB")
    order_a = Order.objects.create(tenant=t1, client=c1, reference="CMD-A", total_amount=Decimal("10000"), status=Order.Status.CONFIRMED)
    order_b = Order.objects.create(tenant=t2, client=c2, reference="CMD-B", total_amount=Decimal("10000"), status=Order.Status.CONFIRMED)
    ensure_default_stages(t1)
    ensure_default_stages(t2)
    ensure_progress_for_order(order_a)
    ensure_progress_for_order(order_b)
    prog_a = ProductionProgress.all_objects.filter(order=order_a).first()
    prog_b = ProductionProgress.all_objects.filter(order=order_b).first()
    stage_b = ProductionStage.all_objects.filter(tenant=t2).first()
    return t1, t2, o1, order_a, order_b, prog_a, prog_b, stage_b


@pytest.mark.django_db
def test_list_isolated(setup_two):
    t1, t2, o1, order_a, order_b, _, _, _ = setup_two
    http = HttpClient()
    http.force_login(o1)
    pks = [o.pk for o in http.get(reverse("production:list")).context["orders"]]
    assert order_a.pk in pks
    assert order_b.pk not in pks


@pytest.mark.django_db
def test_progress_action_cross_tenant_forbidden(setup_two):
    t1, t2, o1, _, _, _, prog_b, _ = setup_two
    http = HttpClient()
    http.force_login(o1)
    response = http.post(reverse("production:progress_action", args=[prog_b.pk, "start"]))
    assert response.status_code == 404


@pytest.mark.django_db
def test_stage_update_cross_tenant_forbidden(setup_two):
    t1, t2, o1, _, _, _, _, stage_b = setup_two
    http = HttpClient()
    http.force_login(o1)
    response = http.post(
        reverse("production:stage_update", args=[stage_b.pk]),
        {"name": "Hack", "order": "1", "is_active": "on"},
    )
    assert response.status_code == 404