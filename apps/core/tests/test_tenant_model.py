"""Tests du modèle Tenant (création, slug auto)."""

import pytest

from apps.tenants.models import Tenant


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


@pytest.mark.django_db
def test_tenant_str():
    tenant = Tenant.objects.create(name="Mon Atelier")
    assert str(tenant) == "Mon Atelier"