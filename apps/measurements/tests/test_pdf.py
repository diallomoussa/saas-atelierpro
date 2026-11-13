"""Smoke test du PDF WeasyPrint."""

from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.measurements.models import GarmentType, Measurement
from apps.tenants.models import Tenant


@pytest.mark.django_db
def test_pdf_generation(client):
    tenant = Tenant.objects.create(name="Atelier PDF")
    owner = User.objects.create_user(
        email="p@p.x", password="x", first_name="P", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    client_obj = Client.objects.create(tenant=tenant, nom="Test", prenom="PDF")
    gt = GarmentType.objects.create(
        tenant=tenant, name="Chemise",
        fields_schema=[{"key": "poitrine", "label": "Poitrine", "unit": "cm"}],
    )
    m = Measurement.objects.create(
        tenant=tenant, client=client_obj, garment_type=gt, version=1,
        values={"poitrine": "102"},
    )
    client.force_login(owner)
    response = client.get(reverse("measurements:pdf", args=[m.pk]))
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert response.content[:4] == b"%PDF"  # signature PDF