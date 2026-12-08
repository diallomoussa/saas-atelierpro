"""Tests de la page 'Mon abonnement'."""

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
    Plan.objects.all().delete()
    plan = Plan.objects.create(
        name="Essentiel",
        price_monthly=5000,
        price_yearly=50000,
        is_active=True,
    )
    tenant = Tenant.objects.create(name="Atelier Sub")
    owner = User.objects.create_user(
        email="owner@sub.test", password="x",
        first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    return tenant, owner, plan


@pytest.mark.django_db
def test_subscription_view_requires_login(client, setup):
    response = client.get(reverse("tenants:subscription"))
    assert response.status_code == 302
    assert "/accounts/login/" in response.url


@pytest.mark.django_db
def test_subscription_view_with_trial(client, setup):
    tenant, owner, plan = setup
    Subscription.objects.create(
        tenant=tenant, plan=plan,
        status=Subscription.Status.TRIAL, is_trial=True,
        trial_ends_at=timezone.now() + timedelta(days=7),
    )
    client.force_login(owner)
    response = client.get(reverse("tenants:subscription"))
    assert response.status_code == 200
    content = response.content.decode()
    assert "Essentiel" in content
    assert "Essai" in content


@pytest.mark.django_db
def test_subscription_view_with_active(client, setup):
    tenant, owner, plan = setup
    Subscription.objects.create(
        tenant=tenant, plan=plan,
        status=Subscription.Status.ACTIVE,
    )
    client.force_login(owner)
    response = client.get(reverse("tenants:subscription"))
    assert response.status_code == 200
    content = response.content.decode()
    assert "Essentiel" in content
    assert "Actif" in content


@pytest.mark.django_db
def test_subscription_view_without_subscription(client, setup):
    tenant, owner, plan = setup
    client.force_login(owner)
    response = client.get(reverse("tenants:subscription"))
    assert response.status_code == 200
    assert "Aucun abonnement actif" in response.content.decode()


@pytest.mark.django_db
def test_subscription_view_shows_history(client, setup):
    tenant, owner, plan = setup
    Subscription.objects.create(
        tenant=tenant, plan=plan, status=Subscription.Status.CANCELLED,
    )
    Subscription.objects.create(
        tenant=tenant, plan=plan, status=Subscription.Status.ACTIVE,
    )
    client.force_login(owner)
    response = client.get(reverse("tenants:subscription"))
    assert response.status_code == 200
    content = response.content.decode()
    assert "Historique" in content


@pytest.mark.django_db
def test_subscription_view_isolated_between_tenants(client, setup):
    tenant, owner, plan = setup

    other_tenant = Tenant.objects.create(name="Autre Atelier")
    other_owner = User.objects.create_user(
        email="other@sub.test", password="x",
        first_name="Autre", last_name="O",
        tenant=other_tenant, role=User.Role.OWNER,
    )
    Subscription.objects.create(
        tenant=other_tenant, plan=plan, status=Subscription.Status.ACTIVE,
    )

    client.force_login(owner)
    response = client.get(reverse("tenants:subscription"))
    content = response.content.decode()
    assert "Autre Atelier" not in content