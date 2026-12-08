"""Tests des filtres et du tri vitrine publique."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.catalog.models import ReadyToWearItem, Subcategory
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Boutique Test")

    # 5 produits de test avec des caractéristiques variées
    item1 = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe rouge", category="robe",
        price=Decimal("25000"), stock_quantity=5,
    )
    item2 = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe bleue", category="robe",
        price=Decimal("30000"), stock_quantity=0,
        brand="Élégance",
    )
    item3 = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Chemise blanche", category="chemise",
        price=Decimal("15000"), promotional_price=Decimal("12000"),
        stock_quantity=10,
    )
    item4 = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Pantalon noir", category="pantalon",
        price=Decimal("20000"), stock_quantity=3, is_featured=True,
    )
    item5 = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe de soirée", category="robe",
        price=Decimal("50000"), stock_quantity=2,
        subcategory=Subcategory.all_objects.create(
            tenant=tenant, category="robe", name="Robe de soirée",
        ),
    )

    # Marquer un produit comme "populaire"
    item5.views_count = 100
    item5.save()

    return tenant


def _get_items(client, tenant, params=None):
    url = reverse("catalog:public_list", args=[tenant.slug])
    if params:
        qs = "&".join(f"{k}={v}" for k, v in params.items())
        url += f"?{qs}"
    response = client.get(url)
    assert response.status_code == 200
    return response.context["items"]


# ----------------------------------------------------------------------
# Filtres
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_filter_by_category(client, ctx):
    items = _get_items(client, ctx, {"category": "robe"})
    names = [i.name for i in items]
    assert "Robe rouge" in names
    assert "Robe bleue" in names
    assert "Robe de soirée" in names
    assert "Chemise blanche" not in names


@pytest.mark.django_db
def test_filter_by_brand(client, ctx):
    items = _get_items(client, ctx, {"brand": "Élégance"})
    names = [i.name for i in items]
    assert names == ["Robe bleue"]


@pytest.mark.django_db
def test_filter_in_stock(client, ctx):
    items = _get_items(client, ctx, {"availability": "in_stock"})
    names = [i.name for i in items]
    assert "Robe bleue" not in names  # stock 0
    assert "Robe rouge" in names  # stock 5


@pytest.mark.django_db
def test_filter_out_of_stock(client, ctx):
    items = _get_items(client, ctx, {"availability": "out_of_stock"})
    names = [i.name for i in items]
    assert names == ["Robe bleue"]


@pytest.mark.django_db
def test_filter_promo_yes(client, ctx):
    items = _get_items(client, ctx, {"promo": "yes"})
    names = [i.name for i in items]
    assert names == ["Chemise blanche"]


@pytest.mark.django_db
def test_filter_promo_no(client, ctx):
    items = _get_items(client, ctx, {"promo": "no"})
    names = [i.name for i in items]
    assert "Chemise blanche" not in names


@pytest.mark.django_db
def test_filter_price_range(client, ctx):
    items = _get_items(client, ctx, {"price_min": "18000", "price_max": "35000"})
    names = [i.name for i in items]
    # Robe rouge 25000, Robe bleue 30000, Pantalon 20000
    assert "Robe rouge" in names
    assert "Robe bleue" in names
    assert "Pantalon noir" in names
    assert "Chemise blanche" not in names  # 12000 < 18000


@pytest.mark.django_db
def test_filter_price_uses_promo(client, ctx):
    """Le filtre prix utilise le prix promo quand il est présent."""
    items = _get_items(client, ctx, {"price_max": "13000"})
    names = [i.name for i in items]
    assert names == ["Chemise blanche"]  # 12000 en promo


@pytest.mark.django_db
def test_filter_search_by_name(client, ctx):
    items = _get_items(client, ctx, {"q": "rouge"})
    names = [i.name for i in items]
    assert names == ["Robe rouge"]


# ----------------------------------------------------------------------
# Tri
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_sort_price_asc(client, ctx):
    items = _get_items(client, ctx, {"sort": "price_asc"})
    names = [i.name for i in items]
    # Chemise 12000 (promo) < Pantalon 20000 < Robe rouge 25000 < Robe bleue 30000 < Robe soirée 50000
    assert names[0] == "Chemise blanche"
    assert names[-1] == "Robe de soirée"


@pytest.mark.django_db
def test_sort_price_desc(client, ctx):
    items = _get_items(client, ctx, {"sort": "price_desc"})
    names = [i.name for i in items]
    assert names[0] == "Robe de soirée"


@pytest.mark.django_db
def test_sort_popular(client, ctx):
    items = _get_items(client, ctx, {"sort": "popular"})
    names = [i.name for i in items]
    assert names[0] == "Robe de soirée"  # views_count = 100


# ----------------------------------------------------------------------
# Combinaisons
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_combined_filters(client, ctx):
    items = _get_items(client, ctx, {
        "category": "robe",
        "availability": "in_stock",
    })
    names = [i.name for i in items]
    assert "Robe rouge" in names
    assert "Robe de soirée" in names
    assert "Robe bleue" not in names  # stock 0


# ----------------------------------------------------------------------
# Compteur et état
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_total_results_count(client, ctx):
    from django.urls import reverse
    url = reverse("catalog:public_list", args=[ctx.slug]) + "?category=robe"
    response = client.get(url)
    assert response.context["total_results"] == 3  # 3 robes


@pytest.mark.django_db
def test_has_active_filters_flag(client, ctx):
    from django.urls import reverse
    url = reverse("catalog:public_list", args=[ctx.slug])
    response = client.get(url)
    assert response.context["has_active_filters"] is False

    response = client.get(url + "?category=robe")
    assert response.context["has_active_filters"] is True


# ----------------------------------------------------------------------
# Isolation
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_isolation_between_tenants(client, ctx):
    """Les filtres ne révèlent que les produits du tenant."""
    other_tenant = Tenant.objects.create(name="Autre Boutique")
    ReadyToWearItem.all_objects.create(
        tenant=other_tenant, name="Robe autre", category="robe",
        price=Decimal("25000"), stock_quantity=10,
    )
    items = _get_items(client, ctx, {"category": "robe"})
    names = [i.name for i in items]
    assert "Robe autre" not in names