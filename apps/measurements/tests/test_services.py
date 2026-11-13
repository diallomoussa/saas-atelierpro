"""Tests des services mesures."""

from __future__ import annotations

import pytest

from apps.clients.models import Client
from apps.measurements.models import GarmentType, Measurement
from apps.measurements.services import (
    ensure_default_garment_types,
    next_measurement_version,
)
from apps.tenants.models import Tenant


@pytest.mark.django_db
def test_ensure_default_creates_four_types():
    tenant = Tenant.objects.create(name="Atelier Defaut")
    assert GarmentType.all_objects.filter(tenant=tenant).count() == 0
    ensure_default_garment_types(tenant)
    types = GarmentType.all_objects.filter(tenant=tenant)
    assert types.count() == 4
    assert set(types.values_list("name", flat=True)) == {"Chemise", "Pantalon", "Robe", "Boubou"}


@pytest.mark.django_db
def test_ensure_default_idempotent():
    tenant = Tenant.objects.create(name="Atelier Idempotent")
    ensure_default_garment_types(tenant)
    ensure_default_garment_types(tenant)
    assert GarmentType.all_objects.filter(tenant=tenant).count() == 4


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Version")
    client = Client.objects.create(tenant=tenant, nom="X")
    gt = GarmentType.objects.create(tenant=tenant, name="Chemise")
    return tenant, client, gt


@pytest.mark.django_db
def test_next_version_first(ctx):
    tenant, client, gt = ctx
    assert next_measurement_version(client, gt) == 1


@pytest.mark.django_db
def test_next_version_increment(ctx):
    tenant, client, gt = ctx
    Measurement.objects.create(
        tenant=tenant, client=client, garment_type=gt, version=1
    )
    assert next_measurement_version(client, gt) == 2