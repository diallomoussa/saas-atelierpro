"""Tests SEO (meta, JSON-LD, sitemap, robots.txt)."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.catalog.models import ReadyToWearItem
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier SEO")
    item = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe en bazin",
        category="robe", price=Decimal("25000"),
        description="Une magnifique robe en bazin.",
        stock_quantity=5,
    )
    return tenant, item


@pytest.mark.django_db
def test_product_page_has_meta_tags(client, ctx):
    tenant, item = ctx
    response = client.get(
        reverse("catalog:public_detail", args=[tenant.slug, item.pk])
    )
    assert response.status_code == 200
    content = response.content.decode()
    assert "og:title" in content
    assert "og:description" in content
    assert "og:type" in content
    assert 'name="description"' in content


@pytest.mark.django_db
def test_product_page_has_json_ld(client, ctx):
    tenant, item = ctx
    response = client.get(
        reverse("catalog:public_detail", args=[tenant.slug, item.pk])
    )
    content = response.content.decode()
    assert "application/ld+json" in content
    assert '"@type": "Product"' in content
    assert "Robe en bazin" in content
    assert '"priceCurrency": "XOF"' in content


@pytest.mark.django_db
def test_product_json_ld_promo_price(client, ctx):
    tenant, item = ctx
    item.promotional_price = Decimal("20000")
    item.save()
    response = client.get(
        reverse("catalog:public_detail", args=[tenant.slug, item.pk])
    )
    content = response.content.decode()
    assert '"price": "20000' in content


@pytest.mark.django_db
def test_favorites_page_noindex(client, ctx):
    tenant, _ = ctx
    response = client.get(
        reverse("catalog:public_favorites", args=[tenant.slug])
    )
    content = response.content.decode()
    assert 'name="robots"' in content
    assert "noindex" in content


@pytest.mark.django_db
def test_sitemap_accessible(client):
    response = client.get("/sitemap.xml")
    assert response.status_code == 200
    assert "application/xml" in response["Content-Type"]


@pytest.mark.django_db
def test_robots_txt_accessible(client):
    response = client.get("/robots.txt")
    assert response.status_code == 200
    content = response.content.decode()
    assert "User-agent: *" in content
    assert "Sitemap:" in content
    assert "/sitemap.xml" in content