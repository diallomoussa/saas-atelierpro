"""Tests de l'upload de photo pour les clients."""

from __future__ import annotations

from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.accounts.models import User
from apps.clients.models import Client
from apps.tenants.models import Tenant


def _png_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (10, 10), "blue").save(buf, "PNG")
    buf.seek(0)
    return buf.read()


@pytest.fixture
def ctx(db, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    tenant = Tenant.objects.create(name="Atelier Photo")
    owner = User.objects.create_user(
        email="o@photo.test", password="x", first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    return tenant, owner


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.mark.django_db
def test_create_client_with_photo(logged, ctx):
    _, _ = ctx
    photo = SimpleUploadedFile("me.png", _png_bytes(), content_type="image/png")
    response = logged.post(reverse("clients:create"), {
        "nom": "Diallo",
        "prenom": "Fatou",
        "genre": "F",
        "telephone": "",
        "whatsapp": "",
        "email": "",
        "ville": "",
        "adresse": "",
        "photo": photo,
        "notes": "",
    })
    assert response.status_code == 302
    c = Client.all_objects.get(nom="Diallo")
    assert c.photo.name.endswith(".png")