"""Tests fonctionnels du back-office SaaS."""

from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.saas_admin.models import AuditLog
from apps.tenants.models import Plan, Subscription, Tenant
from apps.tenants.models import Subscription

@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier A")
    owner = User.objects.create_user(
        email="o@a.test", password="x", first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    saas = User.objects.create_superuser(
        email="s@s.test", password="x", first_name="S", last_name="S"
    )
    plan = Plan.objects.create(name="Essentiel", price_monthly=5000)
    Subscription.objects.create(tenant=tenant, plan=plan, status=Subscription.Status.ACTIVE)
    return tenant, owner, saas, plan


@pytest.mark.django_db
def test_dashboard_kpis(client, ctx):
    _, _, saas, _ = ctx
    client.force_login(saas)
    response = client.get(reverse("saas_admin:dashboard"))
    assert response.status_code == 200
    content = response.content.decode()
    assert "MRR" in content
    assert "Atelier A" in content


@pytest.mark.django_db
def test_suspend_tenant(client, ctx):
    tenant, owner, saas, _ = ctx
    client.force_login(saas)
    response = client.post(reverse("saas_admin:tenant_suspend", args=[tenant.pk]))
    assert response.status_code == 302
    tenant.refresh_from_db()
    assert tenant.status == Tenant.Status.SUSPENDED
    # Audit enregistré
    assert AuditLog.objects.filter(action=AuditLog.Action.TENANT_SUSPENDED).exists()
    # Connexion bloquée
    owner_client = client.__class__()
    login = owner_client.post(reverse("accounts:login"), {"username": "o@a.test", "password": "x"})
    assert login.status_code == 200  # formulaire revalidé
    # Pas de session ouverte
    assert "_auth_user_id" not in owner_client.session


@pytest.mark.django_db
def test_reactivate_tenant(client, ctx):
    tenant, _, saas, _ = ctx
    tenant.status = Tenant.Status.SUSPENDED
    tenant.save()
    client.force_login(saas)
    response = client.post(reverse("saas_admin:tenant_reactivate", args=[tenant.pk]))
    assert response.status_code == 302
    tenant.refresh_from_db()
    assert tenant.status == Tenant.Status.ACTIVE
    assert AuditLog.objects.filter(action=AuditLog.Action.TENANT_REACTIVATED).exists()


@pytest.mark.django_db
def test_plan_create(client, ctx):
    _, _, saas, _ = ctx
    client.force_login(saas)
    response = client.post(reverse("saas_admin:plan_create"), {
        "name": "Pro",
        "description": "",
        "price_monthly": "15000",
        "price_yearly": "150000",
        "max_users": "10",
        "max_orders_per_month": "",
        "max_clients": "",
        "is_active": "on",
        "sort_order": "2",
    })
    assert response.status_code == 302
    assert Plan.objects.filter(name="Pro").exists()
    assert AuditLog.objects.filter(action=AuditLog.Action.PLAN_CREATED).exists()


@pytest.mark.django_db
def test_plan_update(client, ctx):
    _, _, saas, plan = ctx
    client.force_login(saas)
    response = client.post(reverse("saas_admin:plan_update", args=[plan.pk]), {
        "name": "Essentiel",
        "description": "",
        "price_monthly": "6000",
        "price_yearly": "60000",
        "max_users": "3",
        "max_orders_per_month": "",
        "max_clients": "",
        "is_active": "on",
        "sort_order": "1",
    })
    assert response.status_code == 302
    plan.refresh_from_db()
    assert plan.price_monthly == 6000
    assert AuditLog.objects.filter(action=AuditLog.Action.PLAN_UPDATED).exists()

@pytest.mark.django_db
def test_activate_subscription(client, ctx):
    """L'éditeur active un abonnement annuel pour un atelier."""
    tenant, owner, saas, plan = ctx
    tenant.status = Tenant.Status.TRIAL
    tenant.save()
    client.force_login(saas)

    response = client.post(
        reverse("saas_admin:subscription_activate", args=[tenant.pk]),
        {"plan": plan.pk, "period": "yearly", "method": "mobile_money", "reference": "OM-123", "notes": ""},
    )
    assert response.status_code == 302
    tenant.refresh_from_db()
    assert tenant.status == Tenant.Status.ACTIVE
    sub = tenant.current_subscription
    assert sub.status == Subscription.Status.ACTIVE
    assert sub.is_trial is False
    assert sub.current_period_end is not None
    assert AuditLog.objects.filter(action=AuditLog.Action.SUBSCRIPTION_ACTIVATED).exists()


@pytest.mark.django_db
def test_activate_subscription_monthly(client, ctx):
    """Activation mensuelle avec calcul des dates."""
    tenant, _, saas, plan = ctx
    client.force_login(saas)
    from datetime import date
    response = client.post(
        reverse("saas_admin:subscription_activate", args=[tenant.pk]),
        {"plan": plan.pk, "period": "monthly", "method": "cash", "reference": "", "notes": ""},
    )
    assert response.status_code == 302
    sub = Subscription.objects.get(tenant=tenant, status=Subscription.Status.ACTIVE)
    delta = (sub.current_period_end - date.today()).days
    assert 28 <= delta <= 31