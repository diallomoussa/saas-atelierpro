"""Tests de la génération de thumbnails et du srcset."""

from __future__ import annotations

import os
from io import BytesIO
from types import SimpleNamespace

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from PIL import Image

from apps.catalog.utils import generate_thumbnails, get_srcset


def _make_test_image(width: int = 1200, height: int = 1600) -> SimpleUploadedFile:
    """Génère une image JPEG 1200×1600 de test."""
    buffer = BytesIO()
    img = Image.new("RGB", (width, height), (100, 150, 200))
    img.save(buffer, format="JPEG")
    buffer.seek(0)
    return SimpleUploadedFile(
        "test.jpg", buffer.read(), content_type="image/jpeg"
    )


@pytest.fixture
def temp_media(tmp_path, settings):
    """Redirige MEDIA_ROOT vers tmp_path pour les tests."""
    settings.MEDIA_ROOT = tmp_path
    settings.MEDIA_URL = "/media/"
    return tmp_path


def _make_fake_image_field(saved_name: str, media_root) -> SimpleNamespace:
    """Construit un objet minimal imitant un ImageField Django.

    `SimpleNamespace` est utilisé pour éviter les pièges de portée du corps
    de classe qui ne capture pas toujours les variables de la fonction.
    """
    full_path = os.path.join(str(media_root), saved_name)
    return SimpleNamespace(name=saved_name, path=full_path)


# ----------------------------------------------------------------------
# generate_thumbnails
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_generate_thumbnails_creates_3_files(temp_media):
    from django.core.files.storage import default_storage

    test_image = _make_test_image()
    saved_name = default_storage.save("catalog/test.jpg", test_image)

    fake = _make_fake_image_field(saved_name, temp_media)
    result = generate_thumbnails(fake)

    assert "thumb" in result
    assert "medium" in result
    assert "large" in result

    for size_name in ("thumb", "medium", "large"):
        thumb_path = temp_media / "catalog" / f"test_{size_name}.webp"
        assert thumb_path.exists(), f"Fichier {size_name} manquant"
        assert thumb_path.stat().st_size > 0, f"Fichier {size_name} vide"


@pytest.mark.django_db
def test_generate_thumbnails_idempotent(temp_media):
    from django.core.files.storage import default_storage

    test_image = _make_test_image()
    saved_name = default_storage.save("catalog/test2.jpg", test_image)
    fake = _make_fake_image_field(saved_name, temp_media)

    result1 = generate_thumbnails(fake)
    result2 = generate_thumbnails(fake)

    assert result1 == result2


@pytest.mark.django_db
def test_generate_thumbnails_empty_image():
    fake = SimpleNamespace(name="", path="")
    assert generate_thumbnails(fake) == {}


# ----------------------------------------------------------------------
# get_srcset
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_get_srcset_returns_empty_if_no_thumbnails(temp_media):
    from django.core.files.storage import default_storage

    test_image = _make_test_image()
    saved_name = default_storage.save("catalog/test3.jpg", test_image)
    fake = _make_fake_image_field(saved_name, temp_media)

    # Pas de thumbnails générés → srcset vide
    assert get_srcset(fake) == ""


@pytest.mark.django_db
def test_get_srcset_after_generation(temp_media):
    from django.core.files.storage import default_storage

    test_image = _make_test_image()
    saved_name = default_storage.save("catalog/test4.jpg", test_image)
    fake = _make_fake_image_field(saved_name, temp_media)

    generate_thumbnails(fake)
    srcset = get_srcset(fake)

    assert "200w" in srcset
    assert "400w" in srcset
    assert "800w" in srcset
    assert "_thumb.webp" in srcset
    assert "_medium.webp" in srcset
    assert "_large.webp" in srcset


# ----------------------------------------------------------------------
# Signal
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_signal_generates_thumbnails_on_image_save(temp_media):
    """Lors de la création d'une ReadyToWearImage, les thumbnails sont générés."""
    from apps.catalog.models import ReadyToWearImage, ReadyToWearItem
    from apps.tenants.models import Tenant

    tenant = Tenant.objects.create(name="Test Signal")
    item = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Robe", price=10000,
    )

    test_image = _make_test_image()
    gallery_image = ReadyToWearImage.all_objects.create(
        tenant=tenant, item=item, image=test_image,
    )

    base_name = os.path.splitext(os.path.basename(gallery_image.image.name))[0]
    base_dir = os.path.dirname(gallery_image.image.name)
    for size_name in ("thumb", "medium", "large"):
        thumb_path = temp_media / base_dir / f"{base_name}_{size_name}.webp"
        assert thumb_path.exists(), f"Thumbnail {size_name} manquant"