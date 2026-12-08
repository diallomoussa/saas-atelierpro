"""Tests des collections."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.catalog.models import Collection, ReadyToWearItem
from apps.catalog.services import ensure_default_collections
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Collections")
    item_new = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Nouveau", category="robe",
        price=Decimal("25000"),
        is_new_until=timezone.localdate() + timedelta(days=10),
    )
    item_promo = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Promo", category="chemise",
        price=Decimal("20000"), promotional_price=Decimal("15000"),
    )
    item_featured = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Featured", category="robe",
        price=Decimal("30000"), is_featured=True,
    )
    return tenant, item_new, item_promo, item_featured


# ----------------------------------------------------------------------
# Modèle
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_collection_auto_slug(ctx):
    tenant, _, _, _ = ctx
    col = Collection.all_objects.create(
        tenant=tenant, name="Collection Été",
    )
    assert col.slug == "collection-ete"


@pytest.mark.django_db
def test_get_products_new(ctx):
    tenant, item_new, _, _ = ctx
    col = Collection.all_objects.create(
        tenant=tenant, name="Nouveautés", auto_rule="new",
    )
    products = list(col.get_products())
    assert item_new in products


@pytest.mark.django_db
def test_get_products_promo(ctx):
    tenant, _, item_promo, _ = ctx
    col = Collection.all_objects.create(
        tenant=tenant, name="Promos", auto_rule="promo",
    )
    products = list(col.get_products())
    assert item_promo in products


@pytest.mark.django_db
def test_get_products_featured(ctx):
    tenant, _, _, item_featured = ctx
    col = Collection.all_objects.create(
        tenant=tenant, name="Featured", auto_rule="featured",
    )
    products = list(col.get_products())
    assert item_featured in products


@pytest.mark.django_db
def test_get_products_manual(ctx):
    tenant, item_new, item_promo, _ = ctx
    col = Collection.all_objects.create(
        tenant=tenant, name="Ma collection", auto_rule="none",
    )
    col.products.add(item_new, item_promo)
    products = list(col.get_products())
    assert len(products) == 2
    assert item_new in products
    assert item_promo in products


# ----------------------------------------------------------------------
# Service
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_ensure_default_collections(ctx):
    tenant, _, _, _ = ctx
    ensure_default_collections(tenant)
    collections = Collection.all_objects.filter(tenant=tenant)
    assert collections.count() == 3
    slugs = set(collections.values_list("slug", flat=True))
    assert slugs == {"nouveautes", "promotions", "a-la-une"}


@pytest.mark.django_db
def test_ensure_default_collections_idempotent(ctx):
    tenant, _, _, _ = ctx
    ensure_default_collections(tenant)
    ensure_default_collections(tenant)
    assert Collection.all_objects.filter(tenant=tenant).count() == 3


# ----------------------------------------------------------------------
# Vues publiques
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_public_collection_list(client, ctx):
    tenant, _, _, _ = ctx
    response = client.get(
        reverse("catalog:public_collection_list", args=[tenant.slug])
    )
    assert response.status_code == 200
    content = response.content.decode()
    assert "Nos collections" in content


@pytest.mark.django_db
def test_public_collection_detail(client, ctx):
    tenant, item_new, _, _ = ctx
    col = Collection.all_objects.create(
        tenant=tenant, name="Nouveautés", auto_rule="new",
    )
    response = client.get(
        reverse("catalog:public_collection_detail", args=[tenant.slug, col.slug])
    )
    assert response.status_code == 200
    content = response.content.decode()
    assert "Nouveautés" in content
    assert "Nouveau" in content  # le nom du produit


@pytest.mark.django_db
def test_public_collection_isolated(client, ctx):
    """Une collection d'un autre tenant n'est pas accessible."""
    tenant, _, _, _ = ctx
    other_tenant = Tenant.objects.create(name="Autre")
    other_col = Collection.all_objects.create(
        tenant=other_tenant, name="Autre Col", auto_rule="new",
    )
    response = client.get(
        reverse("catalog:public_collection_detail", args=[tenant.slug, other_col.slug])
    )
    assert response.status_code == 404