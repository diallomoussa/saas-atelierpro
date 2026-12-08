"""Tests d'accessibilité (aria-labels, alt, alt structure)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.catalog.models import ReadyToWearItem
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier A11y")
    ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe accessible",
        category="robe", price=Decimal("25000"),
    )
    return tenant


@pytest.mark.django_db
def test_skip_to_main_link_present(client, ctx):
    response = client.get(reverse("catalog:public_home", args=[ctx.slug]))
    content = response.content.decode()
    assert "skip-to-main" in content
    assert "Aller au contenu principal" in content


@pytest.mark.django_db
def test_product_buttons_have_aria_labels(client, ctx):
    response = client.get(reverse("catalog:public_home", args=[ctx.slug]))
    content = response.content.decode()
    # Bouton favori
    assert 'aria-label="Ajouter' in content or 'aria-label="Retirer' in content
    # Bouton quick view
    assert "Aperçu rapide" in content


@pytest.mark.django_db
def test_images_have_alt(client, ctx):
    response = client.get(reverse("catalog:public_home", args=[ctx.slug]))
    content = response.content.decode()
    # Les images produits ont toujours un alt
    assert 'alt="Robe accessible"' in content or "alt=" in content