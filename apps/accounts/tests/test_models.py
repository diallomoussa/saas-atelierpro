"""Tests du modèle User et de son manager."""

from __future__ import annotations

import pytest
from django.core.exceptions import ValidationError

from apps.accounts.models import User
from apps.tenants.models import Tenant


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(name="Atelier Test")


@pytest.mark.django_db
def test_create_user_normalizes_email(tenant):
    user = User.objects.create_user(
        email="Jean.Dupont@Example.COM",
        password="secret123",
        first_name="Jean",
        last_name="Dupont",
        tenant=tenant,
        role=User.Role.OWNER,
    )
    assert user.email == "jean.dupont@example.com"
    assert user.check_password("secret123")
    assert user.is_active is True
    assert user.is_staff is False
    assert user.is_superuser is False


@pytest.mark.django_db
def test_create_user_requires_email(tenant):
    with pytest.raises(ValueError, match="email"):
        User.objects.create_user(
            email="",
            password="x",
            first_name="A",
            last_name="B",
            tenant=tenant,
        )


@pytest.mark.django_db
def test_create_superuser_saas_admin():
    su = User.objects.create_superuser(
        email="Admin@AtelierPro.COM",
        password="rootroot",
        first_name="Super",
        last_name="Admin",
    )
    assert su.email == "admin@atelierpro.com"
    assert su.is_staff is True
    assert su.is_superuser is True
    assert su.role == User.Role.SAAS_ADMIN
    assert su.tenant is None
    assert su.is_saas_admin is True
    assert su.check_password("rootroot")


@pytest.mark.django_db
def test_get_by_natural_key_case_insensitive(tenant):
    User.objects.create_user(
        email="test@example.com",
        password="x",
        first_name="A",
        last_name="B",
        tenant=tenant,
    )
    found = User.objects.get_by_natural_key("TEST@Example.Com")
    assert found.email == "test@example.com"


@pytest.mark.django_db
def test_user_str_uses_full_name(tenant):
    user = User.objects.create_user(
        email="a@b.com",
        password="x",
        first_name="Awa",
        last_name="Traoré",
        tenant=tenant,
    )
    assert str(user) == "Awa Traoré"


@pytest.mark.django_db
def test_user_clean_rejects_saas_admin_with_tenant(tenant):
    user = User(
        email="x@y.com",
        first_name="X",
        last_name="Y",
        role=User.Role.SAAS_ADMIN,
        tenant=tenant,
    )
    with pytest.raises(ValidationError, match="administrateur SaaS"):
        user.full_clean()


@pytest.mark.django_db
def test_user_clean_rejects_tenant_user_without_tenant():
    user = User(
        email="x@y.com",
        first_name="X",
        last_name="Y",
        role=User.Role.OWNER,
    )
    with pytest.raises(ValidationError, match="rattaché à un atelier"):
        user.full_clean()


@pytest.mark.django_db
def test_user_is_tenant_admin(tenant):
    owner = User.objects.create_user(
        email="o@o.com", password="x",
        first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    couturier = User.objects.create_user(
        email="c@c.com", password="x",
        first_name="C", last_name="C",
        tenant=tenant, role=User.Role.COUTURIER,
    )
    assert owner.is_tenant_admin is True
    assert couturier.is_tenant_admin is False