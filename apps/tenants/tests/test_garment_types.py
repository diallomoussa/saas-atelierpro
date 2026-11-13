"""Tests du CRUD des types de vêtements."""

from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.measurements.models import GarmentType
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier GT")
    owner = User.objects.create_user(
        email="o@gt.test", password="x", first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    return tenant, owner


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


def _payload(name, fields, order="1"):
    data = {
        "name": name,
        "order": order,
        "form-TOTAL_FORMS": str(len(fields)),
        "form-INITIAL_FORMS": "0",
        "form-MIN_NUM_FORMS": "1",
        "form-MAX_NUM_FORMS": "1000",
    }
    for i, (key, label, unit) in enumerate(fields):
        data[f"form-{i}-key"] = key
        data[f"form-{i}-label"] = label
        data[f"form-{i}-unit"] = unit
    return data


@pytest.mark.django_db
def test_list_requires_login(client):
    assert client.get(reverse("measurements:garment_type_list")).status_code == 302


@pytest.mark.django_db
def test_list_accessible(logged):
    response = logged.get(reverse("measurements:garment_type_list"))
    assert response.status_code == 200


@pytest.mark.django_db
def test_create_garment_type(logged, ctx):
    tenant, _ = ctx
    response = logged.post(
        reverse("measurements:garment_type_create"),
        _payload("Kaftan", [("poitrine", "Poitrine", "cm"), ("longueur", "Longueur", "cm")]),
    )
    assert response.status_code == 302
    gt = GarmentType.all_objects.get(tenant=tenant, name="Kaftan")
    assert len(gt.fields_schema) == 2
    assert gt.fields_schema[0]["key"] == "poitrine"
    assert gt.fields_schema[1]["unit"] == "cm"


@pytest.mark.django_db
def test_create_without_fields_rejected(logged):
    response = logged.post(
        reverse("measurements:garment_type_create"),
        _payload("Vide", [("", "", "")]),
    )
    assert response.status_code == 200  # revalidé
    assert GarmentType.all_objects.filter(name="Vide").count() == 0


@pytest.mark.django_db
def test_update_garment_type(logged, ctx):
    tenant, _ = ctx
    gt = GarmentType.all_objects.create(
        tenant=tenant, name="Robe", fields_schema=[{"key": "poitrine", "label": "Poitrine", "unit": "cm"}],
    )
    response = logged.post(
        reverse("measurements:garment_type_update", args=[gt.pk]),
        _payload("Robe longue", [("taille", "Taille", "cm")]),
    )
    assert response.status_code == 302
    gt.refresh_from_db()
    assert gt.name == "Robe longue"
    assert gt.fields_schema == [{"key": "taille", "label": "Taille", "unit": "cm"}]


@pytest.mark.django_db
def test_delete_garment_type(logged, ctx):
    tenant, _ = ctx
    gt = GarmentType.all_objects.create(tenant=tenant, name="Temp")
    response = logged.post(reverse("measurements:garment_type_delete", args=[gt.pk]))
    assert response.status_code == 302
    gt.refresh_from_db()
    assert gt.is_deleted is True


@pytest.mark.django_db
def test_isolation_cross_tenant(client):
    t1 = Tenant.objects.create(name="A")
    t2 = Tenant.objects.create(name="B")
    o1 = User.objects.create_user(email="a@a.gt", password="x", first_name="A", last_name="A", tenant=t1, role=User.Role.OWNER)
    gt2 = GarmentType.all_objects.create(tenant=t2, name="HiddenGT")
    client.force_login(o1)
    response = client.post(
        reverse("measurements:garment_type_update", args=[gt2.pk]),
        _payload("Hack", [("k", "K", "cm")]),
    )
    assert response.status_code == 404
    gt2.refresh_from_db()
    assert gt2.name == "HiddenGT"