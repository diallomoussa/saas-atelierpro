"""Tests des vues d'authentification."""

from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.tenants.models import Tenant


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(name="Atelier Vue")


@pytest.fixture
def owner(tenant):
    return User.objects.create_user(
        email="owner@example.com",
        password="secret123",
        first_name="Proprio",
        last_name="Test",
        tenant=tenant,
        role=User.Role.OWNER,
    )


@pytest.mark.django_db
def test_login_page_accessible(client):
    response = client.get(reverse("accounts:login"))
    assert response.status_code == 200
    assert "Connexion" in response.content.decode()


@pytest.mark.django_db
def test_login_success(client, owner):
    response = client.post(
        reverse("accounts:login"),
        {"username": "owner@example.com", "password": "secret123"},
    )
    assert response.status_code == 302
    assert response.url == "/"


@pytest.mark.django_db
def test_login_case_insensitive(client, owner):
    response = client.post(
        reverse("accounts:login"),
        {"username": "OWNER@Example.com", "password": "secret123"},
    )
    assert response.status_code == 302


@pytest.mark.django_db
def test_login_failure(client, owner):
    response = client.post(
        reverse("accounts:login"),
        {"username": "owner@example.com", "password": "wrong"},
    )
    assert response.status_code == 200  # reste sur la page
    assert "login" in response.request["PATH_INFO"]


@pytest.mark.django_db
def test_logout(client, owner):
    client.force_login(owner)
    response = client.post(reverse("accounts:logout"))
    assert response.status_code == 302


@pytest.mark.django_db
def test_profile_requires_login(client):
    response = client.get(reverse("accounts:profile"))
    assert response.status_code == 302
    assert "/accounts/login/" in response.url

@pytest.mark.django_db
def test_profile_accessible_when_logged_in(client, owner):
    client.force_login(owner)
    response = client.get(reverse("accounts:profile"))
    assert response.status_code == 200
    content = response.content.decode()
    assert "owner@example.com" in content
    # Le nouveau profile (Phase 2) affiche les informations sous forme de
    # liste de définitions : "Nom complet", "Email", "Rôle", "Atelier".
    assert "Nom complet" in content
    assert "Rôle" in content

@pytest.mark.django_db
def test_profile_update_identity(client, owner):
    client.force_login(owner)
    response = client.post(reverse("accounts:profile_edit"), {
        "first_name": "Fatoumata",
        "last_name": "Diallo",
        "phone": "+223 70 12 34 56",
    })
    assert response.status_code == 302
    owner.refresh_from_db()
    assert owner.first_name == "Fatoumata"
    assert owner.last_name == "Diallo"
    assert owner.phone == "+223 70 12 34 56"