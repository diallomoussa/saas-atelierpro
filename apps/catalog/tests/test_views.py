"""Tests des vues du catalogue prêt-à-porter."""

from __future__ import annotations

from decimal import Decimal
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.accounts.models import User
from apps.catalog.models import ReadyToWearItem
from apps.tenants.models import Tenant


def _png_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (10, 10), "white").save(buf, "PNG")
    buf.seek(0)
    return buf.read()


@pytest.fixture
def ctx(db, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    tenant = Tenant.objects.create(name="Atelier Vues Catalogue")
    owner = User.objects.create_user(
        email="owner@catalog.test", password="x",
        first_name="Owner", last_name="Test",
        tenant=tenant, role=User.Role.OWNER,
    )
    return tenant, owner


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.fixture
def item(ctx):
    tenant, _ = ctx
    return ReadyToWearItem.all_objects.create(
        tenant=tenant,
        name="Boubou Test",
        price=Decimal("25000"),
        category=ReadyToWearItem.Category.BOUBOU,
        image=SimpleUploadedFile("test.png", _png_bytes(), content_type="image/png"),
    )


# ----------------------------------------------------------------------
# Liste
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_list_requires_login(client):
    response = client.get(reverse("catalog:item_list"))
    assert response.status_code == 302
    assert "/accounts/login/" in response.url


@pytest.mark.django_db
def test_list_accessible(logged):
    response = logged.get(reverse("catalog:item_list"))
    assert response.status_code == 200
    assert "Catalogue" in response.content.decode()


@pytest.mark.django_db
def test_list_shows_items(logged, item):
    response = logged.get(reverse("catalog:item_list"))
    assert "Boubou Test" in response.content.decode()


@pytest.mark.django_db
def test_list_filters_by_category(logged, ctx, item):
    tenant, _ = ctx
    ReadyToWearItem.all_objects.create(
        tenant=tenant,
        name="Robe Test",
        price=Decimal("15000"),
        category=ReadyToWearItem.Category.ROBE,
        image=SimpleUploadedFile("robe.png", _png_bytes(), content_type="image/png"),
    )
    response = logged.get(reverse("catalog:item_list") + "?category=boubou")
    content = response.content.decode()
    assert "Boubou Test" in content
    assert "Robe Test" not in content


@pytest.mark.django_db
def test_list_filters_by_search(logged, item):
    response = logged.get(reverse("catalog:item_list") + "?q=Boubou")
    assert "Boubou Test" in response.content.decode()

@pytest.mark.django_db
def test_list_filters_by_status_active(logged, ctx):
    tenant, _ = ctx
    ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Masqué",
        price=Decimal("1000"), is_active=False,
        image=SimpleUploadedFile("m.png", _png_bytes(), content_type="image/png"),
    )
    ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Visible",
        price=Decimal("1000"), is_active=True,
        image=SimpleUploadedFile("v.png", _png_bytes(), content_type="image/png"),
    )
    response = logged.get(reverse("catalog:item_list") + "?status=active")
    # Vérifier via le contexte (liste d'items filtrés), pas via le HTML brut
    # (le texte "Masqué" apparaît dans l'option <select> "Masqués" du filtre).
    items = response.context["items"]
    names = [i.name for i in items]
    assert "Visible" in names
    assert "Masqué" not in names

# ----------------------------------------------------------------------
# Création
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_create_item(logged, ctx):
    tenant, _ = ctx
    response = logged.post(reverse("catalog:item_create"), {
        "name": "Nouveau Boubou",
        "category": "boubou",
        "price": "30000",
        "image": SimpleUploadedFile("new.png", _png_bytes(), content_type="image/png"),
        "description": "Magnifique boubou",
        "tags": "wax, brodé",
        "is_active": "on",
        "is_available": "on",
        # Formset images (obligatoire même vide)
        "gallery_images-TOTAL_FORMS": "0",
        "gallery_images-INITIAL_FORMS": "0",
        "gallery_images-MIN_NUM_FORMS": "0",
        "gallery_images-MAX_NUM_FORMS": "8",
    })
    assert response.status_code == 302
    assert ReadyToWearItem.all_objects.filter(tenant=tenant, name="Nouveau Boubou").exists()

@pytest.mark.django_db
def test_create_without_image_rejected(logged):
    response = logged.post(reverse("catalog:item_create"), {
        "name": "Sans image",
        "category": "autre",
        "price": "1000",
    })
    assert response.status_code == 200
    assert ReadyToWearItem.all_objects.filter(name="Sans image").count() == 0


# ----------------------------------------------------------------------
# Édition
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_update_item(logged, item):
    response = logged.post(
        reverse("catalog:item_update", args=[item.pk]),
        {
            "name": "Boubou Modifié",
            "category": "boubou",
            "price": "35000",
            "description": "",
            "tags": "",
            "is_active": "on",
            "is_available": "on",
            # Formset images (obligatoire même vide)
            "gallery_images-TOTAL_FORMS": "0",
            "gallery_images-INITIAL_FORMS": "0",
            "gallery_images-MIN_NUM_FORMS": "0",
            "gallery_images-MAX_NUM_FORMS": "8",
        },
    )
    assert response.status_code == 302
    item.refresh_from_db()
    assert item.name == "Boubou Modifié"
    assert item.price == Decimal("35000")

# ----------------------------------------------------------------------
# Suppression (soft delete)
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_delete_item_soft(logged, item):
    response = logged.post(reverse("catalog:item_delete", args=[item.pk]))
    assert response.status_code == 302
    item.refresh_from_db()
    assert item.is_deleted is True


# ----------------------------------------------------------------------
# get_dashboard_url
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_get_dashboard_url(item):
    url = item.get_dashboard_url()
    assert str(item.pk) in url
    assert "/modifier/" in url


# ----------------------------------------------------------------------
# Isolation multi-tenant
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_isolation_between_tenants(client, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    t1 = Tenant.objects.create(name="Atelier A")
    t2 = Tenant.objects.create(name="Atelier B")
    o1 = User.objects.create_user(
        email="a@a.cat", password="x", first_name="A", last_name="A",
        tenant=t1, role=User.Role.OWNER,
    )
    item_b = ReadyToWearItem.all_objects.create(
        tenant=t2, name="SecretB", price=Decimal("1000"),
        image=SimpleUploadedFile("secret.png", _png_bytes(), content_type="image/png"),
    )
    client.force_login(o1)

    # Liste : ne voit pas l'article de B
    response = client.get(reverse("catalog:item_list"))
    assert "SecretB" not in response.content.decode()

    # Édition : 404
    response = client.get(reverse("catalog:item_update", args=[item_b.pk]))
    assert response.status_code == 404

    # Suppression : 404
    response = client.post(reverse("catalog:item_delete", args=[item_b.pk]))
    assert response.status_code == 404
    item_b.refresh_from_db()
    assert item_b.is_deleted is False

# ----------------------------------------------------------------------
# Test : présence des liens Catalogue dans la sidebar
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_sidebar_contains_catalog_links(client):
    """La sidebar du dashboard doit afficher Prêt-à-porter + Ma boutique."""
    from apps.accounts.models import User
    from apps.tenants.models import Tenant

    tenant = Tenant.objects.create(name="Atelier Sidebar Test")
    owner = User.objects.create_user(
        email="sidebar@catalog.test",
        password="x",
        first_name="Side",
        last_name="Bar",
        tenant=tenant,
        role=User.Role.OWNER,
    )
    client.force_login(owner)
    response = client.get("/dashboard/")
    assert response.status_code == 200
    content = response.content.decode()

    # Vérification des deux entrées Catalogue
    assert "Prêt-à-porter" in content, "Lien Prêt-à-porter absent de la sidebar"
    assert "Ma boutique" in content, "Lien Ma boutique absent de la sidebar"

    # Vérification que les URLs sont correctes
    assert f'/catalog/boutique/{tenant.slug}/' in content, (
        f"URL publique absente : /catalog/boutique/{tenant.slug}/"
    )