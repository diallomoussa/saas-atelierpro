"""Tests des modèles de l'app tenants."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.utils import timezone

from apps.tenants.models import Plan, Subscription, Tenant, TenantSettings


# ----------------------------------------------------------------------
# Tenant
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_tenant_creation_generates_slug():
    tenant = Tenant.objects.create(name="Atelier Élégance")
    assert tenant.slug == "atelier-elegance"
    assert tenant.status == Tenant.Status.TRIAL


@pytest.mark.django_db
def test_tenant_slug_uniqueness():
    Tenant.objects.create(name="Atelier Couture")
    second = Tenant.objects.create(name="Atelier Couture")
    assert second.slug == "atelier-couture-2"


# ----------------------------------------------------------------------
# TenantSettings
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_tenant_settings_auto_created():
    tenant = Tenant.objects.create(name="Atelier Auto")
    settings = TenantSettings.objects.get(tenant=tenant)
    assert settings.currency == TenantSettings.Currency.XOF
    assert settings.default_reference_prefix == "CMD"
    assert settings.receipt_prefix == "REC"
    assert settings.timezone == "Africa/Bamako"


@pytest.mark.django_db
def test_tenant_settings_str():
    tenant = Tenant.objects.create(name="Atelier Test")
    settings = tenant.tenant_settings
    assert str(settings) == "Paramètres de Atelier Test"


# ----------------------------------------------------------------------
# Plan
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_plan_creation_generates_slug():
    plan = Plan.objects.create(
        name="Essentiel",
        price_monthly=Decimal("5000"),
        price_yearly=Decimal("50000"),
    )
    assert plan.slug == "essentiel"
    assert plan.is_active is True


@pytest.mark.django_db
def test_plan_slug_uniqueness():
    """Deux noms différents produisant le même slug → suffixe numérique.

    `Plan.name` est unique : on ne peut pas créer deux plans nommés
    exactement "Pro". En revanche, "Pro" et "PRO" sont des noms distincts
    (contrainte respectée) mais slugifient tous deux en "pro". Le second
    doit donc recevoir le slug "pro-2".
    """
    Plan.objects.create(name="Pro")
    second = Plan.objects.create(name="PRO")
    assert second.slug == "pro-2"


@pytest.mark.django_db
def test_plan_defaults():
    plan = Plan.objects.create(name="Premium")
    assert plan.price_monthly == Decimal("0")
    assert plan.features == {}
    assert plan.max_users is None  # illimité


# ----------------------------------------------------------------------
# Subscription
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_subscription_creation():
    tenant = Tenant.objects.create(name="Atelier Sub")
    plan = Plan.objects.create(name="Essentiel")
    sub = Subscription.objects.create(tenant=tenant, plan=plan)

    assert sub.status == Subscription.Status.TRIAL
    assert sub.is_active is True
    assert sub.is_trial is False  # pas automatiquement un essai
    assert str(sub) == "Atelier Sub — Essentiel (Essai)"


@pytest.mark.django_db
def test_subscription_is_trial_expired():
    tenant = Tenant.objects.create(name="Atelier Exp")
    plan = Plan.objects.create(name="Essentiel")
    sub = Subscription.objects.create(
        tenant=tenant,
        plan=plan,
        status=Subscription.Status.TRIAL,
        is_trial=True,
        trial_ends_at=timezone.now() - timezone.timedelta(seconds=1),
    )
    assert sub.is_trial_expired is True


@pytest.mark.django_db
def test_tenant_current_subscription():
    tenant = Tenant.objects.create(name="Atelier Courant")
    plan = Plan.objects.create(name="Essentiel")
    Subscription.objects.create(
        tenant=tenant,
        plan=plan,
        status=Subscription.Status.CANCELLED,
    )
    active = Subscription.objects.create(
        tenant=tenant,
        plan=plan,
        status=Subscription.Status.ACTIVE,
    )
    assert tenant.current_subscription == active
    assert tenant.has_active_subscription is True


@pytest.mark.django_db
def test_tenant_without_active_subscription():
    tenant = Tenant.objects.create(name="Atelier Sans Sub")
    assert tenant.current_subscription is None
    assert tenant.has_active_subscription is False