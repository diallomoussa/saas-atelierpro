"""Tests du système de favoris (session)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.catalog.models import ReadyToWearItem
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Favoris Test")
    item = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe favori", price=Decimal("25000"),
    )
    return tenant, item


@pytest.mark.django_db
def test_toggle_favorite_adds(client, ctx):
    tenant, item = ctx
    response = client.post(
        reverse("catalog:public_favorite_toggle", args=[tenant.slug, item.pk])
    )
    assert response.status_code == 200
    data = response.json()
    assert data["is_favorite"] is True
    assert data["count"] == 1


@pytest.mark.django_db
def test_toggle_favorite_twice_removes(client, ctx):
    tenant, item = ctx
    url = reverse("catalog:public_favorite_toggle", args=[tenant.slug, item.pk])
    client.post(url)  # add
    response = client.post(url)  # remove
    data = response.json()
    assert data["is_favorite"] is False
    assert data["count"] == 0


@pytest.mark.django_db
def test_favorites_page_empty(client, ctx):
    tenant, _ = ctx
    response = client.get(
        reverse("catalog:public_favorites", args=[tenant.slug])
    )
    assert response.status_code == 200
    content = response.content.decode()
    assert "liste est vide" in content or "Aucun produit en favori" in content


@pytest.mark.django_db
def test_favorites_page_with_item(client, ctx):
    tenant, item = ctx
    client.post(
        reverse("catalog:public_favorite_toggle", args=[tenant.slug, item.pk])
    )
    response = client.get(
        reverse("catalog:public_favorites", args=[tenant.slug])
    )
    assert response.status_code == 200
    content = response.content.decode()
    assert "Robe favori" in content


@pytest.mark.django_db
def test_favorites_isolated_by_tenant(client, ctx):
    tenant, item = ctx
    other_tenant = Tenant.objects.create(name="Autre Favoris")

    client.post(
        reverse("catalog:public_favorite_toggle", args=[tenant.slug, item.pk])
    )
    # Page favoris du 2e tenant
    response = client.get(
        reverse("catalog:public_favorites", args=[other_tenant.slug])
    )
    content = response.content.decode()
    assert "Robe favori" not in content