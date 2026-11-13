"""Tests du dispatch racine et de la vue tableau de bord."""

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


# ----------------------------------------------------------------------
# Dispatch racine
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_root_anonymous_shows_landing(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "Cr\u00e9er mon atelier" in response.content.decode()


@pytest.mark.django_db
def test_root_authenticated_redirects_to_dashboard(client, owner):
    client.force_login(owner)
    response = client.get("/")
    assert response.status_code == 302
    assert response.url == reverse("dashboard:home")


# ----------------------------------------------------------------------
# Vue dashboard
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_dashboard_requires_login(client):
    response = client.get(reverse("dashboard:home"))
    assert response.status_code == 302
    assert "/accounts/login/" in response.url


@pytest.mark.django_db
def test_dashboard_accessible_for_tenant_user(client, owner):
    client.force_login(owner)
    response = client.get(reverse("dashboard:home"))
    assert response.status_code == 200
    content = response.content.decode()
    assert "Tableau de bord" in content
    assert "Atelier Dash" in content
    assert "Bienvenue, Fatou" in content


@pytest.mark.django_db
def test_dashboard_saas_admin_redirected_to_admin(client, saas_admin):
    client.force_login(saas_admin)
    response = client.get(reverse("dashboard:home"))
    assert response.status_code == 302
    assert response.url == "/admin/"


# ----------------------------------------------------------------------
# Sidebar & layout
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_dashboard_renders_sidebar_and_topbar(client, owner):
    client.force_login(owner)
    content = client.get(reverse("dashboard:home")).content.decode()
    # Sidebar marque + section
    assert "AtelierPro" in content
    assert "Tableau de bord" in content
    # Topbar : nom utilisateur
    assert "Fatou" in content
    # Liens disabled
    assert "bient\u00f4t" in content