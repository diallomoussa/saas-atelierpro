"""Tests du middleware de blocage après expiration d'abonnement."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.tenants.models import Plan, Subscription, Tenant


@pytest.fixture
def setup(db):
    """Crée un tenant, un owner, et un plan actif."""
    # Supprimer les plans seedés pour contrôle
    Plan.objects.all().delete()

    plan = Plan.objects.create(
        name="Test Plan",
        price_monthly=10000,
        price_yearly=100000,
        is_active=True,
    )
    tenant = Tenant.objects.create(name="Atelier Test")
    owner = User.objects.create_user(
        email="gate@test.ml",
        password="x",
        first_name="G",
        last_name="T",
        tenant=tenant,
        role=User.Role.OWNER,
    )
    return tenant, owner, plan


# ----------------------------------------------------------------------
# Essai actif
# ----------------------------------------------------------------------
@pytest.mark.django_db
@override_settings(SUBSCRIPTION_ENFORCEMENT_ENABLED=True)
def test_active_trial_allows_access(client, setup):
    tenant, owner, plan = setup
    Subscription.objects.create(
        tenant=tenant,
        plan=plan,
        status=Subscription.Status.TRIAL,
        is_trial=True,
        trial_ends_at=timezone.now() + timedelta(days=7),
    )
    client.force_login(owner)
    response = client.get(reverse("dashboard:home"))
    assert response.status_code == 200


# ----------------------------------------------------------------------
# Essai expiré
# ----------------------------------------------------------------------
@pytest.mark.django_db
@override_settings(SUBSCRIPTION_ENFORCEMENT_ENABLED=True)
def test_expired_trial_blocks(client, setup):
    tenant, owner, plan = setup
    Subscription.objects.create(
        tenant=tenant,
        plan=plan,
        status=Subscription.Status.TRIAL,
        is_trial=True,
        trial_ends_at=timezone.now() - timedelta(days=1),
    )
    client.force_login(owner)
    response = client.get(reverse("dashboard:home"))
    assert response.status_code == 302
    assert "/subscription-expired/" in response.url


# ----------------------------------------------------------------------
# Pas d'abonnement
# ----------------------------------------------------------------------
@pytest.mark.django_db
@override_settings(SUBSCRIPTION_ENFORCEMENT_ENABLED=True)
def test_no_subscription_blocks(client, setup):
    tenant, owner, plan = setup
    # Pas de Subscription créée
    client.force_login(owner)
    response = client.get(reverse("dashboard:home"))
    assert response.status_code == 302
    assert "/subscription-expired/" in response.url


# ----------------------------------------------------------------------
# Abonnement annulé
# ----------------------------------------------------------------------
@pytest.mark.django_db
@override_settings(SUBSCRIPTION_ENFORCEMENT_ENABLED=True)
def test_cancelled_subscription_blocks(client, setup):
    tenant, owner, plan = setup
    Subscription.objects.create(
        tenant=tenant,
        plan=plan,
        status=Subscription.Status.CANCELLED,
    )
    client.force_login(owner)
    response = client.get(reverse("dashboard:home"))
    assert response.status_code == 302
    assert "/subscription-expired/" in response.url


# ----------------------------------------------------------------------
# Abonnement actif
# ----------------------------------------------------------------------
@pytest.mark.django_db
@override_settings(SUBSCRIPTION_ENFORCEMENT_ENABLED=True)
def test_active_subscription_allows_access(client, setup):
    tenant, owner, plan = setup
    Subscription.objects.create(
        tenant=tenant,
        plan=plan,
        status=Subscription.Status.ACTIVE,
    )
    client.force_login(owner)
    response = client.get(reverse("dashboard:home"))
    assert response.status_code == 200


# ----------------------------------------------------------------------
# Exemptions
# ----------------------------------------------------------------------
@pytest.mark.django_db
@override_settings(SUBSCRIPTION_ENFORCEMENT_ENABLED=True)
def test_subscription_expired_page_accessible(client, setup):
    """La page de blocage est accessible même si expiré."""
    tenant, owner, plan = setup
    client.force_login(owner)
    response = client.get(reverse("subscription_expired"))
    assert response.status_code == 200
    assert "expiré" in response.content.decode().lower()


@pytest.mark.django_db
@override_settings(SUBSCRIPTION_ENFORCEMENT_ENABLED=True)
def test_vitrine_public_accessible_without_subscription(client, setup):
    """La vitrine publique reste accessible même si l'abonnement est expiré."""
    tenant, owner, plan = setup
    response = client.get(
        reverse("catalog:public_list", args=[tenant.slug])
    )
    assert response.status_code == 200


@pytest.mark.django_db
@override_settings(SUBSCRIPTION_ENFORCEMENT_ENABLED=True)
def test_login_page_accessible_without_subscription(client, setup):
    response = client.get(reverse("accounts:login"))
    assert response.status_code == 200


@pytest.mark.django_db
@override_settings(SUBSCRIPTION_ENFORCEMENT_ENABLED=True)
def test_anonymous_landing_accessible(client, setup):
    response = client.get("/")
    assert response.status_code == 200


# ----------------------------------------------------------------------
# Super admin SaaS
# ----------------------------------------------------------------------
@pytest.mark.django_db
@override_settings(SUBSCRIPTION_ENFORCEMENT_ENABLED=True)
def test_saas_admin_never_blocked(client, setup):
    saas = User.objects.create_superuser(
        email="saas@gate.test", password="x",
        first_name="S", last_name="A",
    )
    client.force_login(saas)
    response = client.get(reverse("saas_admin:dashboard"))
    assert response.status_code == 200


# ----------------------------------------------------------------------
# Enforcement désactivé
# ----------------------------------------------------------------------
@pytest.mark.django_db
@override_settings(SUBSCRIPTION_ENFORCEMENT_ENABLED=False)
def test_enforcement_disabled_allows_expired(client, setup):
    tenant, owner, plan = setup
    Subscription.objects.create(
        tenant=tenant,
        plan=plan,
        status=Subscription.Status.TRIAL,
        is_trial=True,
        trial_ends_at=timezone.now() - timedelta(days=30),
    )
    client.force_login(owner)
    response = client.get(reverse("dashboard:home"))
    assert response.status_code == 200