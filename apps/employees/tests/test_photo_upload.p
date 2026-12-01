"""Tests de l'upload de photo pour les employés."""

from __future__ import annotations

from io import BytesIO

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image

from apps.accounts.models import User
from apps.employees.models import Employee
from apps.tenants.models import Tenant


def _png_bytes() -> bytes:
    buf = BytesIO()
    Image.new("RGB", (10, 10), "green").save(buf, "PNG")
    buf.seek(0)
    return buf.read()


@pytest.fixture
def ctx(db, tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    tenant = Tenant.objects.create(name="Atelier Photo Emp")
    owner = User.objects.create_user(
        email="o@photo.emp", password="x", first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    return tenant, owner


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.mark.django_db
def test_create_employee_with_photo(logged):
    photo = SimpleUploadedFile("me.png", _png_bytes(), content_type="image/png")
    response = logged.post(reverse("employees:create"), {
        "first_name": "Awa",
        "last_name": "Traoré",
        "function": "couturier",
        "phone": "",
        "address": "",
        "hire_date": "",
        "salary_type": "monthly",
        "monthly_salary": "",
        "price_per_complet": "",
        "is_active": "on",
        "notes": "",
        "photo": photo,
    })
    assert response.status_code == 302
    e = Employee.all_objects.get(first_name="Awa")
    assert e.photo.name.endswith(".png")