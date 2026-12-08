from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Export Co")
    owner = User.objects.create_user(
        email="exp@co.test", password="x",
        first_name="E", last_name="C",
        tenant=tenant, role=User.Role.OWNER,
    )
    Client.objects.create(
        tenant=tenant, nom="Diallo", prenom="Fatou",
        telephone="70123456", ville="Bamako",
    )
    return tenant, owner


@pytest.mark.django_db
def test_export_requires_login(client, ctx):
    response = client.get(reverse("clients:export_csv"))
    assert response.status_code == 302


@pytest.mark.django_db
def test_export_csv_format(client, ctx):
    _, owner = ctx
    client.force_login(owner)
    response = client.get(reverse("clients:export_csv"))
    assert response.status_code == 200
    assert "text/csv" in response["Content-Type"]
    assert "attachment" in response["Content-Disposition"]
    assert "clients-" in response["Content-Disposition"]
    content = response.content.decode("utf-8-sig")
    assert "Nom complet" in content
    assert "Fatou Diallo" in content
    assert "Bamako" in content