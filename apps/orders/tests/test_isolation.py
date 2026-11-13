"""Tests d'isolation multi-tenant sur les commandes."""

from __future__ import annotations

import pytest
from django.test import Client as HttpClient
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.orders.models import Order
from apps.tenants.models import Tenant


@pytest.fixture
def setup_two(db):
    t1 = Tenant.objects.create(name="A")
    t2 = Tenant.objects.create(name="B")
    o1 = User.objects.create_user(email="a@a.o", password="x", first_name="A", last_name="A", tenant=t1, role=User.Role.OWNER)
    o2 = User.objects.create_user(email="b@b.o", password="x", first_name="B", last_name="B", tenant=t2, role=User.Role.OWNER)
    c1 = Client.objects.create(tenant=t1, nom="CA")
    c2 = Client.objects.create(tenant=t2, nom="CB")
    order_a = Order.objects.create(tenant=t1, client=c1, reference="CMD-A")
    order_b = Order.objects.create(tenant=t2, client=c2, reference="CMD-B")
    return t1, t2, o1, o2, order_a, order_b


@pytest.mark.django_db
def test_order_list_isolated(setup_two):
    t1, t2, o1, o2, order_a, order_b = setup_two
    http = HttpClient()
    http.force_login(o1)
    response = http.get(reverse("orders:list"))
    pks = [o.pk for o in response.context["orders"]]
    assert order_a.pk in pks
    assert order_b.pk not in pks


@pytest.mark.django_db
def test_order_detail_cross_tenant_forbidden(setup_two):
    t1, t2, o1, o2, order_a, order_b = setup_two
    http = HttpClient()
    http.force_login(o1)
    response = http.get(reverse("orders:detail", args=[order_b.pk]))
    assert response.status_code == 404


@pytest.mark.django_db
def test_order_update_cross_tenant_forbidden(setup_two):
    t1, t2, o1, o2, order_a, order_b = setup_two
    http = HttpClient()
    http.force_login(o1)
    response = http.get(reverse("orders:update", args=[order_b.pk]))
    assert response.status_code == 404