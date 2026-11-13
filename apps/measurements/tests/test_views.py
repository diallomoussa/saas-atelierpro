"""Tests des vues mesures."""

from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.measurements.models import GarmentType, Measurement
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Vues")
    owner = User.objects.create_user(
        email="o@v.test", password="x",
        first_name="O", last_name="Owner",
        tenant=tenant, role=User.Role.OWNER,
    )
    client = Client.objects.create(tenant=tenant, nom="Diallo", prenom="Fatou")
    gt = GarmentType.objects.create(
        tenant=tenant, name="Chemise",
        fields_schema=[{"key": "poitrine", "label": "Poitrine", "unit": "cm"}],
    )
    return tenant, owner, client, gt


@pytest.fixture
def logged(client, ctx):
    _, owner, _, _ = ctx
    client.force_login(owner)
    return client


@pytest.mark.django_db
def test_list_requires_login(client):
    tenant = Tenant.objects.create(name="X")
    client_obj = Client.objects.create(tenant=tenant, nom="A")
    response = client.get(reverse("measurements:list", args=[client_obj.pk]))
    assert response.status_code == 302


@pytest.mark.django_db
def test_list_creates_default_garments_when_tenant_has_none(client):
    """Visite de la liste → les 4 types par défaut sont créés si le tenant
    n'en a encore aucun.

    Note : on utilise un client fraîchement créé, SANS la fixture `ctx`,
    car `ctx` pré-crée déjà un GarmentType ("Chemise"). Le service
    `ensure_default_garment_types` est idempotent et respecte la
    configuration existante : il ne complète que si la table est vide
    pour ce tenant. C'est le comportement souhaité.
    """
    tenant = Tenant.objects.create(name="Atelier Vierge")
    owner = User.objects.create_user(
        email="v@v.test", password="x",
        first_name="V", last_name="Owner",
        tenant=tenant, role=User.Role.OWNER,
    )
    client_obj = Client.objects.create(tenant=tenant, nom="Vierge")
    client.force_login(owner)

    assert GarmentType.all_objects.filter(tenant=tenant).count() == 0

    response = client.get(reverse("measurements:list", args=[client_obj.pk]))
    assert response.status_code == 200
    assert GarmentType.all_objects.filter(tenant=tenant).count() == 4

@pytest.mark.django_db
def test_create_measurement(logged, ctx):
    _, _, client_obj, gt = ctx
    response = logged.post(
        reverse("measurements:create", args=[client_obj.pk]),
        {"garment_type": gt.pk, "measure_poitrine": "102", "notes": ""},
    )
    assert response.status_code == 302
    m = Measurement.all_objects.get()
    assert m.values == {"poitrine": "102"}
    assert m.version == 1


@pytest.mark.django_db
def test_create_new_version(logged, ctx):
    _, _, client_obj, gt = ctx
    logged.post(reverse("measurements:create", args=[client_obj.pk]), {"garment_type": gt.pk, "measure_poitrine": "100"})
    logged.post(reverse("measurements:create", args=[client_obj.pk]), {"garment_type": gt.pk, "measure_poitrine": "102"})
    versions = sorted(Measurement.all_objects.values_list("version", flat=True))
    assert versions == [1, 2]


@pytest.mark.django_db
def test_detail_shows_values(logged, ctx):
    tenant, _, client_obj, gt = ctx
    m = Measurement.objects.create(
        tenant=tenant, client=client_obj, garment_type=gt, version=1,
        values={"poitrine": "102"},
    )
    response = logged.get(reverse("measurements:detail", args=[m.pk]))
    assert response.status_code == 200
    assert "102" in response.content.decode()


# ----------------------------------------------------------------------
# Isolation
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_isolation_between_tenants(client):
    t1 = Tenant.objects.create(name="Atelier A")
    t2 = Tenant.objects.create(name="Atelier B")
    o1 = User.objects.create_user(email="a@a.x", password="x", first_name="A", last_name="A", tenant=t1, role=User.Role.OWNER)
    Client.objects.create(tenant=t1, nom="SecretA")
    c2 = Client.objects.create(tenant=t2, nom="SecretB")
    client.force_login(o1)
    # Owner A tente d'accéder aux mesures du client B → 404
    response = client.get(reverse("measurements:list", args=[c2.pk]))
    assert response.status_code == 404

@pytest.mark.django_db
def test_list_does_not_override_existing_garment_types(logged, ctx):
    """Si le tenant a déjà un type, la visite ne crée pas les défauts."""
    tenant, _, client_obj, gt_existing = ctx
    assert GarmentType.all_objects.filter(tenant=tenant).count() == 1
    logged.get(reverse("measurements:list", args=[client_obj.pk]))
    # Toujours 1 : pas de seed puisque le tenant est déjà configuré
    assert GarmentType.all_objects.filter(tenant=tenant).count() == 1
    assert GarmentType.all_objects.filter(tenant=tenant, pk=gt_existing.pk).exists()