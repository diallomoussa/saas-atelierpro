"""Tests des paramètres d'atelier."""

from __future__ import annotations

from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.accounts.models import User
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Settings")
    owner = User.objects.create_user(
        email="o@set.test", password="x", first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    couturier = User.objects.create_user(
        email="c@set.test", password="x", first_name="C", last_name="C",
        tenant=tenant, role=User.Role.COUTURIER,
    )
    return tenant, owner, couturier


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.fixture
def temp_media(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    return tmp_path


def _png_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (10, 10), "white").save(buf, "PNG")
    buf.seek(0)
    return buf.read()


@pytest.mark.django_db
def test_settings_requires_login(client):
    response = client.get(reverse("tenants:settings_general"))
    assert response.status_code == 302


@pytest.mark.django_db
def test_settings_denied_to_couturier(client, ctx):
    _, _, couturier = ctx
    client.force_login(couturier)
    response = client.get(reverse("tenants:settings_general"))
    assert response.status_code == 403


@pytest.mark.django_db
def test_settings_get(logged, ctx):
    tenant, _, _ = ctx
    response = logged.get(reverse("tenants:settings_general"))
    assert response.status_code == 200
    content = response.content.decode()
    assert tenant.name in content
    assert tenant.slug in content


@pytest.mark.django_db
def test_settings_update_basic(logged, ctx):
    tenant, _, _ = ctx
    response = logged.post(reverse("tenants:settings_general"), {
        "name": "Atelier Renommé",
        "phone": "+223 70 12 34 56",
        "email": "contact@atelier.test",
        "address": "Rue 123, Bamako",
        "currency": "XOF",
        "timezone": "Africa/Bamako",
        "default_reference_prefix": "FAC",
        "receipt_prefix": "RECU",
        "payment_terms": "Merci de votre confiance.",
    })
    assert response.status_code == 302
    tenant.refresh_from_db()
    assert tenant.name == "Atelier Renommé"
    s = tenant.tenant_settings
    s.refresh_from_db()
    assert s.phone == "+223 70 12 34 56"
    assert s.default_reference_prefix == "FAC"


@pytest.mark.django_db
def test_settings_invalid_timezone(logged):
    response = logged.post(reverse("tenants:settings_general"), {
        "name": "X",
        "timezone": "Mars/Olympus",
        "currency": "XOF",
        "default_reference_prefix": "CMD",
        "receipt_prefix": "REC",
    })
    assert response.status_code == 200  # formulaire revalidé
    assert "Fuseau horaire" in response.content.decode() or "timezone" in response.content.decode()


@pytest.mark.django_db
def test_settings_logo_upload(logged, ctx, temp_media):
    tenant, _, _ = ctx
    logo = SimpleUploadedFile("logo.png", _png_bytes(), content_type="image/png")
    response = logged.post(reverse("tenants:settings_general"), {
        "name": tenant.name,
        "phone": "",
        "email": "",
        "address": "",
        "currency": "XOF",
        "timezone": "Africa/Bamako",
        "default_reference_prefix": "CMD",
        "receipt_prefix": "REC",
        "logo": logo,
    })
    assert response.status_code == 302
    tenant.tenant_settings.refresh_from_db()
    assert tenant.tenant_settings.logo.name.endswith(".png")


@pytest.mark.django_db
def test_settings_isolation(client, ctx):
    """Chaque owner ne voit que son propre atelier."""
    tenant, _, _ = ctx
    other_tenant = Tenant.objects.create(name="Autre Atelier")
    other_owner = User.objects.create_user(
        email="other@set.test", password="x", first_name="Other", last_name="Owner",
        tenant=other_tenant, role=User.Role.OWNER,
    )
    client.force_login(other_owner)
    response = client.get(reverse("tenants:settings_general"))
    assert response.status_code == 200
    content = response.content.decode()
    assert other_tenant.name in content
    assert tenant.name not in content