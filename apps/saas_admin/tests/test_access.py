"""Tests d'accès — sécurité critique."""

from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.tenants.models import Tenant


URLS = [
    "saas_admin:dashboard",
    "saas_admin:tenant_list",
    "saas_admin:plan_list",
    "saas_admin:subscription_list",
    "saas_admin:audit_log",
]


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
    return tenant, owner, saas


@pytest.mark.django_db
@pytest.mark.parametrize("url_name", URLS)
def test_anonymous_redirected_to_login(client, url_name):
    response = client.get(reverse(url_name))
    assert response.status_code == 302
    assert "/accounts/login/" in response.url


@pytest.mark.django_db
@pytest.mark.parametrize("url_name", URLS)
def test_tenant_user_forbidden(client, ctx, url_name):
    _, owner, _ = ctx
    client.force_login(owner)
    response = client.get(reverse(url_name))
    assert response.status_code == 403


@pytest.mark.django_db
@pytest.mark.parametrize("url_name", URLS)
def test_saas_admin_allowed(client, ctx, url_name):
    _, _, saas = ctx
    client.force_login(saas)
    response = client.get(reverse(url_name))
    assert response.status_code == 200