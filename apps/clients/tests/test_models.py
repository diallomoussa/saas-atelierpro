"""Tests du modèle Client."""

from __future__ import annotations

import pytest

from apps.clients.models import Client
from apps.tenants.models import Tenant


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(name="Atelier Modeles")


@pytest.mark.django_db
def test_client_full_name(tenant):
    c = Client.objects.create(tenant=tenant, nom="Diallo", prenom="Fatou")
    assert c.get_full_name() == "Fatou Diallo"
    assert str(c) == "Fatou Diallo"


@pytest.mark.django_db
def test_client_full_name_without_prenom(tenant):
    c = Client.objects.create(tenant=tenant, nom="Traoré", prenom="")
    assert c.get_full_name() == "Traoré"


@pytest.mark.django_db
def test_client_phone_normalized(tenant):
    c = Client(tenant=tenant, nom="X", telephone="+223 70-12-34-56", whatsapp="70 99 88 77")
    c.full_clean()
    assert c.telephone == "22370123456"
    assert c.whatsapp == "70998877"


@pytest.mark.django_db
def test_client_soft_delete(tenant):
    c = Client.objects.create(tenant=tenant, nom="Soft")
    assert c.is_deleted is False
    c.soft_delete()
    assert c.is_deleted is True
    assert c.deleted_at is not None


@pytest.mark.django_db
def test_client_restore(tenant):
    c = Client.objects.create(tenant=tenant, nom="Restore")
    c.soft_delete()
    c.restore()
    assert c.is_deleted is False
    assert c.deleted_at is None