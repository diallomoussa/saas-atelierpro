"""Tests des modèles de mesures."""

from __future__ import annotations

import pytest

from apps.clients.models import Client
from apps.measurements.models import GarmentType, Measurement
from apps.tenants.models import Tenant


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(name="Atelier Mesures")


@pytest.fixture
def client_obj(tenant):
    return Client.objects.create(tenant=tenant, nom="Diallo", prenom="Fatou")


@pytest.fixture
def garment_type(tenant):
    return GarmentType.objects.create(
        tenant=tenant,
        name="Chemise",
        fields_schema=[
            {"key": "poitrine", "label": "Poitrine", "unit": "cm"},
            {"key": "taille", "label": "Taille", "unit": "cm"},
        ],
    )


@pytest.mark.django_db
def test_garment_type_field_count(garment_type):
    assert garment_type.field_count == 2


@pytest.mark.django_db
def test_measurement_creation(client_obj, garment_type, tenant):
    m = Measurement.objects.create(
        tenant=tenant,
        client=client_obj,
        garment_type=garment_type,
        version=1,
        values={"poitrine": "102", "taille": "88"},
    )
    assert m.version == 1
    assert "Chemise" in str(m)
    assert "Fatou Diallo" in str(m)


@pytest.mark.django_db
def test_measurement_summary(client_obj, garment_type, tenant):
    m = Measurement.objects.create(
        tenant=tenant,
        client=client_obj,
        garment_type=garment_type,
        version=1,
        values={"poitrine": "102", "taille": ""},
    )
    assert "Poitrine 102" in m.summary()
    assert "Taille" not in m.summary()


@pytest.mark.django_db
def test_measurement_unique_version(client_obj, garment_type, tenant):
    Measurement.objects.create(
        tenant=tenant, client=client_obj, garment_type=garment_type, version=1
    )
    from django.db import IntegrityError

    with pytest.raises(IntegrityError):
        Measurement.objects.create(
            tenant=tenant, client=client_obj, garment_type=garment_type, version=1
        )


@pytest.mark.django_db
def test_garment_type_unique_per_tenant(tenant):
    GarmentType.objects.create(tenant=tenant, name="Chemise")
    from django.db import IntegrityError

    with pytest.raises(IntegrityError):
        GarmentType.objects.create(tenant=tenant, name="Chemise")