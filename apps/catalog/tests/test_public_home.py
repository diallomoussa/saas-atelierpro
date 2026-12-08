"""Tests de la page d'accueil enrichie de la vitrine."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.urls import reverse
from django.utils import timezone

from apps.catalog.models import ReadyToWearItem
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Boutique Accueil")
    # Produit standard
    ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe classique", category="robe",
        price=Decimal("25000"), stock_quantity=5,
    )
    # Produit à la une
    ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe à la une", category="robe",
        price=Decimal("35000"), stock_quantity=3, is_featured=True,
    )
    # Produit en promotion
    ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe en promo", category="robe",
        price=Decimal("30000"), promotional_price=Decimal("22000"),
        stock_quantity=10,
    )
    # Produit populaire
    pop = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe populaire", category="robe",
        price=Decimal("28000"), stock_quantity=2,
    )
    pop.views_count = 500
    pop.save()
    # Produit nouveau
    ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe nouvelle", category="robe",
        price=Decimal("32000"), stock_quantity=8,
        is_new_until=timezone.localdate() + timedelta(days=15),
    )
    return tenant


# ----------------------------------------------------------------------
# Accès
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_home_accessible(client, ctx):
    response = client.get(reverse("catalog:public_home", args=[ctx.slug]))
    assert response.status_code == 200


@pytest.mark.django_db
def test_home_shows_tenant_name(client, ctx):
    response = client.get(reverse("catalog:public_home", args=[ctx.slug]))
    assert "Boutique Accueil" in response.content.decode()


# ----------------------------------------------------------------------
# Sections
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_home_shows_featured_section(client, ctx):
    response = client.get(reverse("catalog:public_home", args=[ctx.slug]))
    content = response.content.decode()
    assert "À la une" in content
    assert "Robe à la une" in content


@pytest.mark.django_db
def test_home_shows_promotions_section(client, ctx):
    response = client.get(reverse("catalog:public_home", args=[ctx.slug]))
    content = response.content.decode()
    assert "Promotions" in content
    assert "Robe en promo" in content


@pytest.mark.django_db
def test_home_shows_new_items_section(client, ctx):
    response = client.get(reverse("catalog:public_home", args=[ctx.slug]))
    content = response.content.decode()
    assert "Nouveautés" in content
    assert "Robe nouvelle" in content


@pytest.mark.django_db
def test_home_shows_popular_section(client, ctx):
    response = client.get(reverse("catalog:public_home", args=[ctx.slug]))
    content = response.content.decode()
    assert "Les plus populaires" in content
    assert "Robe populaire" in content


@pytest.mark.django_db
def test_home_shows_categories_section(client, ctx):
    response = client.get(reverse("catalog:public_home", args=[ctx.slug]))
    content = response.content.decode()
    assert "Nos catégories" in content
    assert "Robe" in content


@pytest.mark.django_db
def test_home_shows_contact_block(client, ctx):
    response = client.get(reverse("catalog:public_home", args=[ctx.slug]))
    content = response.content.decode()
    assert "Une question" in content


# ----------------------------------------------------------------------
# État vide
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_home_empty_state(client):
    tenant = Tenant.objects.create(name="Boutique Vide")
    response = client.get(reverse("catalog:public_home", args=[tenant.slug]))
    content = response.content.decode()
    assert "Boutique en préparation" in content


# ----------------------------------------------------------------------
# Lien vers la liste complète
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_home_links_to_full_listing(client, ctx):
    response = client.get(reverse("catalog:public_home", args=[ctx.slug]))
    content = response.content.decode()
    full_listing_url = reverse("catalog:public_list", args=[ctx.slug])
    assert full_listing_url in content


# ----------------------------------------------------------------------
# Isolation
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_home_isolation(client, ctx):
    other_tenant = Tenant.objects.create(name="Autre Boutique")
    ReadyToWearItem.all_objects.create(
        tenant=other_tenant, name="Robe secrète", category="robe",
        price=Decimal("25000"), is_featured=True,
    )
    response = client.get(reverse("catalog:public_home", args=[ctx.slug]))
    content = response.content.decode()
    assert "Robe secrète" not in content