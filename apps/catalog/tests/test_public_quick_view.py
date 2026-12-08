"""Tests du quick view JSON."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.catalog.models import ReadyToWearItem
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Quick View Test")
    item = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe test", category="robe",
        price=Decimal("25000"), stock_quantity=5,
    )
    return tenant, item


@pytest.mark.django_db
def test_quick_view_returns_json(client, ctx):
    tenant, item = ctx
    response = client.get(
        reverse("catalog:public_quick_view_api", args=[tenant.slug, item.pk])
    )
    assert response.status_code == 200
    assert response["Content-Type"] == "application/json"


@pytest.mark.django_db
def test_quick_view_data_structure(client, ctx):
    tenant, item = ctx
    response = client.get(
        reverse("catalog:public_quick_view_api", args=[tenant.slug, item.pk])
    )
    data = response.json()
    assert data["id"] == item.pk
    assert data["name"] == "Robe test"
    assert data["category"] == "Robe"
    assert "FCFA" in data["price_display"]
    assert data["has_promo"] is False
    assert data["in_stock"] is True


@pytest.mark.django_db
def test_quick_view_with_promo(client, ctx):
    tenant, item = ctx
    item.promotional_price = Decimal("20000")
    item.save()
    response = client.get(
        reverse("catalog:public_quick_view_api", args=[tenant.slug, item.pk])
    )
    data = response.json()
    assert data["has_promo"] is True
    assert data["discount"] == 20


@pytest.mark.django_db
def test_quick_view_isolation(client, ctx):
    """Un produit d'un autre tenant n'est pas accessible."""
    tenant, item = ctx
    other_tenant = Tenant.objects.create(name="Autre QV")
    other_item = ReadyToWearItem.all_objects.create(
        tenant=other_tenant, name="Autre", price=Decimal("10000"),
    )
    response = client.get(
        reverse("catalog:public_quick_view_api", args=[tenant.slug, other_item.pk])
    )
    assert response.status_code == 404