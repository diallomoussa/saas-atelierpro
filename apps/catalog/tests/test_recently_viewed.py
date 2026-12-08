"""Tests des produits similaires et des récemment consultés."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.catalog.models import ReadyToWearItem
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Similaires Test")
    # Produit principal
    main = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe principale", category="robe",
        price=Decimal("25000"), stock_quantity=5,
    )
    # 3 autres robes (similaires)
    r1 = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe A", category="robe",
        price=Decimal("28000"), stock_quantity=3,
    )
    r2 = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe B", category="robe",
        price=Decimal("30000"), stock_quantity=2,
    )
    r3 = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe C", category="robe",
        price=Decimal("32000"), stock_quantity=1,
    )
    # 1 produit d'une autre catégorie
    other = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Chemise", category="chemise",
        price=Decimal("18000"),
    )
    return tenant, main, r1, r2, r3, other


# ----------------------------------------------------------------------
# Similaires
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_similar_items_same_category(client, ctx):
    tenant, main, r1, r2, r3, other = ctx
    response = client.get(
        reverse("catalog:public_detail", args=[tenant.slug, main.pk])
    )
    similar = response.context["similar_items"]
    similar_names = {item.name for item in similar}
    assert "Robe A" in similar_names
    assert "Robe B" in similar_names
    assert "Robe C" in similar_names
    assert "Chemise" not in similar_names


@pytest.mark.django_db
def test_similar_items_excludes_current(client, ctx):
    tenant, main, _, _, _, _ = ctx
    response = client.get(
        reverse("catalog:public_detail", args=[tenant.slug, main.pk])
    )
    similar_pks = [item.pk for item in response.context["similar_items"]]
    assert main.pk not in similar_pks


@pytest.mark.django_db
def test_views_count_increments(client, ctx):
    tenant, main, _, _, _, _ = ctx
    initial = main.views_count
    client.get(reverse("catalog:public_detail", args=[tenant.slug, main.pk]))
    main.refresh_from_db()
    assert main.views_count == initial + 1


@pytest.mark.django_db
def test_views_count_multiple_visits(client, ctx):
    tenant, main, _, _, _, _ = ctx
    for _ in range(3):
        client.get(reverse("catalog:public_detail", args=[tenant.slug, main.pk]))
    main.refresh_from_db()
    assert main.views_count == 3


# ----------------------------------------------------------------------
# Récemment consultés
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_recently_viewed_tracked_in_session(client, ctx):
    tenant, main, r1, _, _, _ = ctx
    client.get(reverse("catalog:public_detail", args=[tenant.slug, main.pk]))
    client.get(reverse("catalog:public_detail", args=[tenant.slug, r1.pk]))
    home = client.get(reverse("catalog:public_home", args=[tenant.slug]))
    recent = home.context["recently_viewed"]
    recent_names = [item.name for item in recent]
    # Plus récent en premier
    assert recent_names[0] == "Robe A"
    assert recent_names[1] == "Robe principale"


@pytest.mark.django_db
def test_recently_viewed_max_5(client, ctx):
    tenant, main, r1, r2, r3, other = ctx
    for item in (main, r1, r2, r3, other):
        client.get(reverse("catalog:public_detail", args=[tenant.slug, item.pk]))
    home = client.get(reverse("catalog:public_home", args=[tenant.slug]))
    assert len(home.context["recently_viewed"]) == 5


@pytest.mark.django_db
def test_recently_viewed_isolated_between_tenants(client, ctx):
    """Les récents d'un tenant ne fuient pas vers un autre."""
    tenant, main, _, _, _, _ = ctx
    other_tenant = Tenant.objects.create(name="Autre")

    client.get(reverse("catalog:public_detail", args=[tenant.slug, main.pk]))
    home = client.get(reverse("catalog:public_home", args=[other_tenant.slug]))
    assert home.context["recently_viewed"] == []