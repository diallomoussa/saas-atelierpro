"""Tests du modèle ReadyToWearItem."""

from __future__ import annotations

from decimal import Decimal
from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image

from apps.catalog.models import ReadyToWearItem
from apps.tenants.models import Tenant


def _png_bytes() -> bytes:
    """Génère une petite image PNG pour les tests."""
    buf = BytesIO()
    Image.new("RGB", (10, 10), "white").save(buf, "PNG")
    buf.seek(0)
    return buf.read()


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(name="Atelier Catalogue")


@pytest.fixture
def temp_media(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


@pytest.fixture
def item(tenant, temp_media):
    return ReadyToWearItem.all_objects.create(
        tenant=tenant,
        name="Boubou Wax",
        price=Decimal("25000"),
        category=ReadyToWearItem.Category.BOUBOU,
        image=SimpleUploadedFile("boubou.png", _png_bytes(), content_type="image/png"),
    )


# ----------------------------------------------------------------------
# Création et slug
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_creation_auto_slug(tenant, temp_media):
    item = ReadyToWearItem.all_objects.create(
        tenant=tenant,
        name="Robe en Bazin",
        price=Decimal("15000"),
        image=SimpleUploadedFile("robe.png", _png_bytes(), content_type="image/png"),
    )
    assert item.slug == "robe-en-bazin"
    assert item.is_active is True
    assert item.is_available is True
    assert item.is_featured is False


@pytest.mark.django_db
def test_slug_unique_par_tenant(tenant, temp_media):
    ReadyToWearItem.all_objects.create(
        tenant=tenant,
        name="Chemise",
        price=Decimal("5000"),
        image=SimpleUploadedFile("c1.png", _png_bytes(), content_type="image/png"),
    )
    item2 = ReadyToWearItem.all_objects.create(
        tenant=tenant,
        name="Chemise",
        price=Decimal("5000"),
        image=SimpleUploadedFile("c2.png", _png_bytes(), content_type="image/png"),
    )
    assert item2.slug == "chemise-2"


@pytest.mark.django_db
def test_slug_unique_entre_tenants(temp_media):
    t1 = Tenant.objects.create(name="Atelier A")
    t2 = Tenant.objects.create(name="Atelier B")
    item1 = ReadyToWearItem.all_objects.create(
        tenant=t1,
        name="Boubou",
        price=Decimal("20000"),
        image=SimpleUploadedFile("b1.png", _png_bytes(), content_type="image/png"),
    )
    item2 = ReadyToWearItem.all_objects.create(
        tenant=t2,
        name="Boubou",
        price=Decimal("20000"),
        image=SimpleUploadedFile("b2.png", _png_bytes(), content_type="image/png"),
    )
    # Le slug peut être identique car unique par tenant
    assert item1.slug == "boubou"
    assert item2.slug == "boubou"


# ----------------------------------------------------------------------
# Propriétés et helpers
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_tags_list(item):
    item.tags = "wax, brodé, cérémonie"
    item.save()
    assert item.tags_list == ["wax", "brodé", "cérémonie"]


@pytest.mark.django_db
def test_tags_list_vide(item):
    assert item.tags_list == []


@pytest.mark.django_db
def test_is_new(item):
    assert item.is_new is True


@pytest.mark.django_db
def test_is_new_old(item):
    item.created_at = timezone.now() - timezone.timedelta(days=10)
    item.save(update_fields=["created_at"])
    assert item.is_new is False


@pytest.mark.django_db
def test_str(item):
    assert str(item) == "Boubou Wax"


# ----------------------------------------------------------------------
# URLs
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_get_absolute_url(item):
    """L'URL publique doit contenir le slug du tenant et de l'article."""
    url = item.get_absolute_url()
    assert item.tenant.slug in url
    assert item.slug in url


# ----------------------------------------------------------------------
# Isolation multi-tenant
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_isolation_manager(tenant, temp_media):
    """Sans contexte tenant, TenantManager retourne un ensemble vide."""
    ReadyToWearItem.all_objects.create(
        tenant=tenant,
        name="Test Isolation",
        price=Decimal("1000"),
        image=SimpleUploadedFile("t.png", _png_bytes(), content_type="image/png"),
    )
    # ReadyToWearItem.objects utilise TenantManager (sans contexte → vide)
    assert ReadyToWearItem.objects.count() == 0
    # all_objects retourne bien l'objet
    assert ReadyToWearItem.all_objects.count() == 1


# ----------------------------------------------------------------------
# Suppression logique (héritage TenantAwareModel)
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_soft_delete(item):
    item.soft_delete()
    assert item.is_deleted is True
    assert item.deleted_at is not None
    # all_objects retourne l'objet même supprimé
    assert ReadyToWearItem.all_objects.filter(pk=item.pk).exists()