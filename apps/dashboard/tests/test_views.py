"""Tests du dispatch racine et du dashboard."""

from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.tenants.models import Tenant


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(name="Atelier Dash")


@pytest.fixture
def owner(tenant):
    return User.objects.create_user(
        email="owner@dash.test",
        password="secret123",
        first_name="Fatou",
        last_name="Diallo",
        tenant=tenant,
        role=User.Role.OWNER,
    )


@pytest.fixture
def saas_admin(db):
    return User.objects.create_superuser(
        email="saas@atelierpro.test",
        password="secret123",
        first_name="Super",
        last_name="Admin",
    )


@pytest.mark.django_db
def test_root_anonymous_shows_landing(client):
    response = client.get("/")
    assert response.status_code == 200
    content = response.content.decode()
    # La landing premium utilise un nouveau CTA navbar.
    assert "Créer un atelier" in content
    assert "AtelierPro" in content


@pytest.mark.django_db
def test_root_authenticated_redirects_to_dashboard(client, owner):
    client.force_login(owner)
    response = client.get("/")
    assert response.status_code == 302
    assert response.url == reverse("dashboard:home")


@pytest.mark.django_db
def test_dashboard_requires_login(client):
    response = client.get(reverse("dashboard:home"))
    assert response.status_code == 302


@pytest.mark.django_db
def test_dashboard_accessible(client, owner):
    client.force_login(owner)
    response = client.get(reverse("dashboard:home"))
    assert response.status_code == 200
    content = response.content.decode()
    assert "Tableau de bord" in content
    assert "Bonjour, Fatou" in content

@pytest.mark.django_db
def test_dashboard_saas_admin_redirected(client, saas_admin):
    client.force_login(saas_admin)
    response = client.get(reverse("dashboard:home"))
    assert response.status_code == 302
    assert response.url == "/saas-admin/dashboard/"


@pytest.mark.django_db
def test_reports_accessible(client, owner):
    client.force_login(owner)
    response = client.get(reverse("dashboard:reports"))
    assert response.status_code == 200
    assert "Rapports" in response.content.decode()


@pytest.mark.django_db
def test_reports_pdf(client, owner):
    client.force_login(owner)
    response = client.get(reverse("dashboard:report_pdf"))
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert response.content[:4] == b"%PDF"


@pytest.mark.django_db
def test_reports_excel(client, owner):
    client.force_login(owner)
    response = client.get(reverse("dashboard:report_excel"))
    assert response.status_code == 200
    assert "spreadsheet" in response["Content-Type"]
    # Signature d'un xlsx (PK)
    assert response.content[:2] == b"PK"