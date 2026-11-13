from __future__ import annotations

from decimal import Decimal

import pytest
from django.test import Client as HttpClient
from django.urls import reverse

from apps.accounts.models import User
from apps.inventory.models import StockItem
from apps.tenants.models import Tenant


@pytest.fixture
def setup_two(db):
    t1 = Tenant.objects.create(name="A")
    t2 = Tenant.objects.create(name="B")
    o1 = User.objects.create_user(email="a@a.inv", password="x", first_name="A", last_name="A", tenant=t1, role=User.Role.OWNER)
    item_a = StockItem.objects.create(tenant=t1, name="BazinA", quantity=Decimal("5"))
    item_b = StockItem.objects.create(tenant=t2, name="BazinB", quantity=Decimal("5"))
    return t1, t2, o1, item_a, item_b


@pytest.mark.django_db
def test_item_list_isolated(setup_two):
    t1, t2, o1, item_a, item_b = setup_two
    http = HttpClient()
    http.force_login(o1)
    pks = [i.pk for i in http.get(reverse("inventory:item_list")).context["items"]]
    assert item_a.pk in pks
    assert item_b.pk not in pks


@pytest.mark.django_db
def test_item_detail_cross_tenant_forbidden(setup_two):
    t1, t2, o1, item_a, item_b = setup_two
    http = HttpClient()
    http.force_login(o1)
    assert http.get(reverse("inventory:item_detail", args=[item_b.pk])).status_code == 404


@pytest.mark.django_db
def test_movement_cross_tenant_forbidden(setup_two):
    t1, t2, o1, item_a, item_b = setup_two
    http = HttpClient()
    http.force_login(o1)
    response = http.post(reverse("inventory:movement_create", args=[item_b.pk]), {
        "movement_type": "in", "quantity": "1", "reason": "",
    })
    assert response.status_code == 404