"""Tests des services d'abonnement."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.tenants.models import Plan, Subscription, Tenant
from apps.tenants.services import (
    DEFAULT_TRIAL_DAYS,
    activate_subscription,
    cancel_subscription,
    create_trial_subscription,
    get_current_subscription,
)


@pytest.fixture
def basic_plan(db):
    return Plan.objects.create(
        name="Essentiel",
        price_monthly=Decimal("5000"),
        price_yearly=Decimal("50000"),
        is_active=True,
    )


@pytest.mark.django_db
def test_get_current_subscription_none():
    tenant = Tenant.objects.create(name="Atelier A")
    assert get_current_subscription(tenant) is None


@pytest.mark.django_db
def test_create_trial_subscription_uses_first_active_plan(basic_plan):
    tenant = Tenant.objects.create(name="Atelier B")
    sub = create_trial_subscription(tenant)

    assert sub.plan == basic_plan
    assert sub.status == Subscription.Status.TRIAL
    assert sub.is_trial is True
    assert sub.trial_ends_at is not None
    # Date de fin ~ dans DEFAULT_TRIAL_DAYS jours
    delta = sub.trial_ends_at - timezone.now()
    assert timedelta(days=DEFAULT_TRIAL_DAYS - 1) < delta < timedelta(
        days=DEFAULT_TRIAL_DAYS + 1
    )


@pytest.mark.django_db
def test_create_trial_subscription_explicit_plan(basic_plan):
    premium = Plan.objects.create(
        name="Premium",
        price_monthly=Decimal("30000"),
        is_active=True,
    )
    tenant = Tenant.objects.create(name="Atelier C")
    sub = create_trial_subscription(tenant, plan=premium, duration_days=7)
    assert sub.plan == premium
    assert sub.is_trial is True


@pytest.mark.django_db
def test_create_trial_subscription_without_active_plan():
    tenant = Tenant.objects.create(name="Atelier D")
    with pytest.raises(ValueError, match="Aucune formule"):
        create_trial_subscription(tenant)


@pytest.mark.django_db
def test_get_current_subscription(basic_plan):
    tenant = Tenant.objects.create(name="Atelier E")
    sub = create_trial_subscription(tenant, plan=basic_plan)
    assert get_current_subscription(tenant) == sub


@pytest.mark.django_db
def test_activate_subscription(basic_plan):
    tenant = Tenant.objects.create(name="Atelier F")
    sub = create_trial_subscription(tenant, plan=basic_plan)
    activate_subscription(sub)
    sub.refresh_from_db()
    assert sub.status == Subscription.Status.ACTIVE
    assert sub.is_trial is False


@pytest.mark.django_db
def test_cancel_subscription(basic_plan):
    tenant = Tenant.objects.create(name="Atelier G")
    sub = create_trial_subscription(tenant, plan=basic_plan)
    cancel_subscription(sub)
    sub.refresh_from_db()
    assert sub.status == Subscription.Status.CANCELLED
    assert sub.cancelled_at is not None
    assert tenant.has_active_subscription is False