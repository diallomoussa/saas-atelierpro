"""Tests des enrichissements produit (P.1)."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.catalog.models import ReadyToWearItem, Subcategory
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Enrichi")
    return tenant


# ----------------------------------------------------------------------
# Subcategory
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_subcategory_auto_slug(ctx):
    sub = Subcategory.all_objects.create(
        tenant=ctx, category="robe", name="Robe de soirée",
    )
    assert sub.slug == "robe-de-soiree"
    assert sub.tenant == ctx


@pytest.mark.django_db
def test_subcategory_slug_unique_per_category(ctx):
    Subcategory.all_objects.create(
        tenant=ctx, category="robe", name="Robe longue",
    )
    second = Subcategory.all_objects.create(
        tenant=ctx, category="robe", name="Robe longue",
    )
    assert second.slug == "robe-longue-2"


# ----------------------------------------------------------------------
# Nouveaux champs
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_item_brand_and_subcategory(ctx):
    sub = Subcategory.all_objects.create(
        tenant=ctx, category="robe", name="Robe de soirée",
    )
    item = ReadyToWearItem.all_objects.create(
        tenant=ctx, name="Robe rouge", price=Decimal("25000"),
        category="robe", subcategory=sub, brand="Élégance",
    )
    assert item.brand == "Élégance"
    assert item.subcategory == sub


@pytest.mark.django_db
def test_item_views_count_default_zero(ctx):
    item = ReadyToWearItem.all_objects.create(
        tenant=ctx, name="Test", price=Decimal("10000"),
    )
    assert item.views_count == 0


# ----------------------------------------------------------------------
# Prix promotionnel
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_promotional_price_valid(ctx):
    item = ReadyToWearItem.all_objects.create(
        tenant=ctx, name="Robe", price=Decimal("25000"),
        promotional_price=Decimal("20000"),
    )
    assert item.is_on_promotion is True
    assert item.effective_price == Decimal("20000")
    assert item.has_discount == 20


@pytest.mark.django_db
def test_promotional_price_invalid(ctx):
    """Un prix promo >= prix normal n'est pas une promo."""
    item = ReadyToWearItem.all_objects.create(
        tenant=ctx, name="Robe", price=Decimal("25000"),
        promotional_price=Decimal("25000"),
    )
    assert item.is_on_promotion is False
    assert item.effective_price == Decimal("25000")
    assert item.has_discount == 0


@pytest.mark.django_db
def test_item_without_promotion(ctx):
    item = ReadyToWearItem.all_objects.create(
        tenant=ctx, name="Robe", price=Decimal("25000"),
    )
    assert item.is_on_promotion is False
    assert item.effective_price == Decimal("25000")
    assert item.has_discount == 0


# ----------------------------------------------------------------------
# is_new_until
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_is_new_until_future(ctx):
    today = timezone.localdate()
    item = ReadyToWearItem.all_objects.create(
        tenant=ctx, name="Robe", price=Decimal("25000"),
        is_new_until=today + timedelta(days=10),
    )
    assert item.is_new is True


@pytest.mark.django_db
def test_is_new_until_past(ctx):
    today = timezone.localdate()
    item = ReadyToWearItem.all_objects.create(
        tenant=ctx, name="Robe", price=Decimal("25000"),
        is_new_until=today - timedelta(days=1),
    )
    assert item.is_new is False


# ----------------------------------------------------------------------
# Flags de préparation (P.9)
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_has_sizes_colors_default_false(ctx):
    item = ReadyToWearItem.all_objects.create(
        tenant=ctx, name="Robe", price=Decimal("25000"),
    )
    assert item.has_sizes is False
    assert item.has_colors is False


# ----------------------------------------------------------------------
# Isolation
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_subcategory_isolated_between_tenants():
    t1 = Tenant.objects.create(name="A")
    t2 = Tenant.objects.create(name="B")
    Subcategory.all_objects.create(tenant=t1, category="robe", name="Robe A")
    Subcategory.all_objects.create(tenant=t2, category="robe", name="Robe B")

    # Le manager tenant-aware filtre par tenant courant (vide hors middleware)
    assert Subcategory.objects.count() == 0
    assert Subcategory.all_objects.count() == 2