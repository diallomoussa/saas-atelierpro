"""Tests de la vue d'ensemble des mesures."""

from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.measurements.models import GarmentType, Measurement
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Index")
    owner = User.objects.create_user(
        email="o@idx.test", password="x", first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    client_a = Client.objects.create(tenant=tenant, nom="Diallo", prenom="Fatou")
    client_b = Client.objects.create(tenant=tenant, nom="Traoré", prenom="Ali")
    gt = GarmentType.objects.create(
        tenant=tenant, name="Chemise",
        fields_schema=[{"key": "poitrine", "label": "Poitrine", "unit": "cm"}],
    )
    m_a = Measurement.objects.create(
        tenant=tenant, client=client_a, garment_type=gt, version=1,
        values={"poitrine": "102"},
    )
    m_b = Measurement.objects.create(
        tenant=tenant, client=client_b, garment_type=gt, version=1,
        values={"poitrine": "98"},
    )
    return tenant, owner, client_a, client_b, m_a, m_b


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.mark.django_db
def test_index_requires_login(client):
    response = client.get(reverse("measurements:index"))
    assert response.status_code == 302
    assert "/accounts/login/" in response.url


@pytest.mark.django_db
def test_index_lists_all_measurements(logged, ctx):
    _, _, _, _, m_a, m_b = ctx
    response = logged.get(reverse("measurements:index"))
    assert response.status_code == 200
    pks = [m.pk for m in response.context["measurements"]]
    assert m_a.pk in pks
    assert m_b.pk in pks


@pytest.mark.django_db
def test_index_search_by_client(logged, ctx):
    _, _, client_a, _, m_a, m_b = ctx
    response = logged.get(reverse("measurements:index") + "?q=Fatou")
    pks = [m.pk for m in response.context["measurements"]]
    assert m_a.pk in pks
    assert m_b.pk not in pks


@pytest.mark.django_db
def test_index_search_by_garment_type(logged, ctx):
    _, _, _, _, m_a, m_b = ctx
    response = logged.get(reverse("measurements:index") + "?q=Chemise")
    pks = [m.pk for m in response.context["measurements"]]
    assert len(pks) == 2  # les deux mesures sont de type Chemise


@pytest.mark.django_db
def test_index_empty_state(logged, ctx):
    tenant, _, _, _, _, _ = ctx
    Measurement.all_objects.filter(tenant=tenant).delete()
    response = logged.get(reverse("measurements:index"))
    assert response.status_code == 200
    assert "Aucune fiche de mesures" in response.content.decode()


@pytest.mark.django_db
def test_index_isolation_between_tenants(client):
    t1 = Tenant.objects.create(name="A")
    t2 = Tenant.objects.create(name="B")
    o1 = User.objects.create_user(
        email="a@a.idx", password="x", first_name="A", last_name="A",
        tenant=t1, role=User.Role.OWNER,
    )
    c1 = Client.objects.create(tenant=t1, nom="ClientA")
    c2 = Client.objects.create(tenant=t2, nom="ClientB")
    gt1 = GarmentType.objects.create(tenant=t1, name="ChemiseA")
    gt2 = GarmentType.objects.create(tenant=t2, name="ChemiseB")
    m_a = Measurement.objects.create(tenant=t1, client=c1, garment_type=gt1, version=1)
    m_b = Measurement.objects.create(tenant=t2, client=c2, garment_type=gt2, version=1)

    client.force_login(o1)
    pks = [m.pk for m in client.get(reverse("measurements:index")).context["measurements"]]
    assert m_a.pk in pks
    assert m_b.pk not in pks