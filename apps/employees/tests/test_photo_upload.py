"""Tests d'upload de photo Employé."""

from __future__ import annotations

from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.accounts.models import User
from apps.employees.models import Employee
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Photo")
    owner = User.objects.create_user(
        email="p@p.emp", password="x", first_name="P", last_name="P",
        tenant=tenant, role=User.Role.OWNER,
    )
    return tenant, owner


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
def test_upload_photo_on_create(logged, ctx, temp_media):
    tenant, _ = ctx
    photo = SimpleUploadedFile("photo.png", _png_bytes(), content_type="image/png")
    response = logged.post(reverse("employees:create"), {
        "first_name": "Avec",
        "last_name": "Photo",
        "function": "couturier",
        "salary_type": "monthly",
        "monthly_salary": "50000",
        "photo": photo,
        "is_active": "on",
    })
    assert response.status_code == 302
    e = Employee.all_objects.get(tenant=tenant, first_name="Avec")
    assert e.photo.name.endswith(".png")
    assert e.photo.name.startswith("employees/photos/")


@pytest.mark.django_db
def test_create_without_photo_ok(logged, ctx):
    tenant, _ = ctx
    response = logged.post(reverse("employees:create"), {
        "first_name": "Sans",
        "last_name": "Photo",
        "function": "couturier",
        "salary_type": "monthly",
        "monthly_salary": "50000",
        "is_active": "on",
    })
    assert response.status_code == 302
    e = Employee.all_objects.get(tenant=tenant, first_name="Sans")
    assert not e.photo


@pytest.mark.django_db
def test_replace_photo(logged, ctx, temp_media):
    tenant, _ = ctx
    e = Employee.all_objects.create(
        tenant=tenant, first_name="X", last_name="Y",
        function="couturier", salary_type="monthly", monthly_salary=40000,
    )
    new_photo = SimpleUploadedFile("new.png", _png_bytes(), content_type="image/png")
    response = logged.post(reverse("employees:update", args=[e.pk]), {
        "first_name": "X",
        "last_name": "Y",
        "function": "couturier",
        "salary_type": "monthly",
        "monthly_salary": "40000",
        "photo": new_photo,
        "is_active": "on",
    })
    assert response.status_code == 302
    e.refresh_from_db()
    assert e.photo.name.endswith(".png")