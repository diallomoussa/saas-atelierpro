"""Tests de l'inscription publique d'un atelier."""

from __future__ import annotations

import pytest
from django.test import Client
from django.urls import reverse

from apps.accounts.models import User
from apps.tenants.models import Plan, Subscription, Tenant, TenantSettings


VALID_PAYLOAD = {
    "atelier_name": "Atelier Élégance",
    "atelier_phone": "+223 70 00 00 00",
    "first_name": "Fatou",
    "last_name": "Diallo",
    "email": "fatou@elegance.test",
    "password1": "MotDePasse!2025",
    "password2": "MotDePasse!2025",
}


# ----------------------------------------------------------------------
# GET
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_signup_page_accessible(client):
    response = client.get(reverse("accounts:signup"))
    assert response.status_code == 200
    assert "Créer mon atelier" in response.content.decode()


@pytest.mark.django_db
def test_signup_redirects_authenticated_user(client):
    tenant = Tenant.objects.create(name="Atelier X")
    user = User.objects.create_user(
        email="x@y.com", password="x",
        first_name="X", last_name="Y",
        tenant=tenant, role=User.Role.OWNER,
    )
    client.force_login(user)
    response = client.get(reverse("accounts:signup"))
    assert response.status_code == 302
    assert response.url == "/"


# ----------------------------------------------------------------------
# POST valide
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_signup_creates_tenant_user_and_subscription(client):
    assert Tenant.objects.count() == 0
    assert User.objects.count() == 0

    response = client.post(reverse("accounts:signup"), VALID_PAYLOAD)

    # Redirection vers l'accueil
    assert response.status_code == 302
    assert response.url == "/"

    # Tenant créé
    assert Tenant.objects.count() == 1
    tenant = Tenant.objects.get()
    assert tenant.name == "Atelier Élégance"
    assert tenant.slug == "atelier-elegance"

    # TenantSettings créés (signal) + téléphone propagé
    settings = TenantSettings.objects.get(tenant=tenant)
    assert settings.phone == "+223 70 00 00 00"

    # User créé, propriétaire du tenant
    assert User.objects.count() == 1
    user = User.objects.get()
    assert user.email == "fatou@elegance.test"
    assert user.first_name == "Fatou"
    assert user.last_name == "Diallo"
    assert user.tenant == tenant
    assert user.role == User.Role.OWNER
    assert user.check_password("MotDePasse!2025")

    # Abonnement d'essai actif créé
    assert Subscription.objects.filter(tenant=tenant).count() == 1
    sub = Subscription.objects.get(tenant=tenant)
    assert sub.status == Subscription.Status.TRIAL
    assert sub.is_trial is True
    assert sub.trial_ends_at is not None

@pytest.mark.django_db
def test_signup_auto_logs_in_user(client):
    response = client.post(reverse("accounts:signup"), VALID_PAYLOAD, follow=False)
    assert response.status_code == 302

    # L'utilisateur est connecté : accès au profil directement
    profile_response = client.get(reverse("accounts:profile"))
    assert profile_response.status_code == 200
    assert "fatou@elegance.test" in profile_response.content.decode()

@pytest.mark.django_db
def test_signup_uses_first_active_plan(client):
    # Les plans sont seedés par la migration de données
    plan = Plan.objects.filter(is_active=True).order_by(
        "sort_order", "price_monthly"
    ).first()
    assert plan is not None

    client.post(reverse("accounts:signup"), VALID_PAYLOAD)
    sub = Subscription.objects.get()
    assert sub.plan == plan


# ----------------------------------------------------------------------
# POST invalides
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_signup_duplicate_email(client):
    client.post(reverse("accounts:signup"), VALID_PAYLOAD)
    assert User.objects.count() == 1

    # Un NOUVEAU visiteur (client distinct, non authentifié) tente
    # de s'inscrire avec le même email → le formulaire doit refuser.
    other_client = Client()
    response = other_client.post(
        reverse("accounts:signup"),
        {**VALID_PAYLOAD, "atelier_name": "Autre Atelier"},
    )
    assert response.status_code == 200  # reste sur le formulaire
    assert User.objects.count() == 1  # pas de doublon
    assert Tenant.objects.count() == 1  # pas de tenant orphelin
    assert b"existe d\xc3\xa9j\xc3\xa0" in response.content  # message du clean_email

@pytest.mark.django_db
def test_signup_weak_password(client):
    payload = {
        **VALID_PAYLOAD,
        "password1": "123",
        "password2": "123",
    }
    response = client.post(reverse("accounts:signup"), payload)
    assert response.status_code == 200
    assert Tenant.objects.count() == 0
    assert User.objects.count() == 0


@pytest.mark.django_db
def test_signup_mismatched_passwords(client):
    payload = {
        **VALID_PAYLOAD,
        "password1": "MotDePasse!2025",
        "password2": "AutreMotDePasse!2025",
    }
    response = client.post(reverse("accounts:signup"), payload)
    assert response.status_code == 200
    assert Tenant.objects.count() == 0


@pytest.mark.django_db
def test_signup_rolls_back_on_duplicate_email(client):
    """Vérifie qu'aucune écriture parasite ne se produit sur doublon email."""
    client.post(reverse("accounts:signup"), VALID_PAYLOAD)
    tenants_before = Tenant.objects.count()
    users_before = User.objects.count()
    subs_before = Subscription.objects.count()

    # Nouveau visiteur, même email → le formulaire refuse avant écriture
    other_client = Client()
    response = other_client.post(
        reverse("accounts:signup"),
        {**VALID_PAYLOAD, "atelier_name": "Autre"},
    )

    assert response.status_code == 200
    assert Tenant.objects.count() == tenants_before
    assert User.objects.count() == users_before
    assert Subscription.objects.count() == subs_before

# ----------------------------------------------------------------------
# Isolation
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_two_signups_create_separate_tenants():
    """Deux inscriptions distinctes → deux tenants isolés."""
    client_a = Client()
    client_a.post(reverse("accounts:signup"), VALID_PAYLOAD)

    client_b = Client()
    client_b.post(
        reverse("accounts:signup"),
        {
            "atelier_name": "Atelier Deux",
            "atelier_phone": "",
            "first_name": "Ali",
            "last_name": "Traoré",
            "email": "ali@deux.test",
            "password1": "MotDePasse!2025",
            "password2": "MotDePasse!2025",
        },
    )

    assert Tenant.objects.count() == 2
    at_a = Tenant.objects.get(slug="atelier-elegance")
    at_b = Tenant.objects.get(slug="atelier-deux")

    owner_a = User.objects.get(email="fatou@elegance.test")
    owner_b = User.objects.get(email="ali@deux.test")

    assert owner_a.tenant == at_a
    assert owner_b.tenant == at_b
    assert owner_a.tenant != owner_b.tenant