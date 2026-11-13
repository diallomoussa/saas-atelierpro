"""Tests du TenantMiddleware."""

import pytest
from django.test import RequestFactory

from apps.core.context import get_current_tenant
from apps.core.middleware import TenantMiddleware
from apps.tenants.models import Tenant


@pytest.mark.django_db
def test_middleware_anonymous_has_no_tenant():
    request = RequestFactory().get("/")
    request.user = type("Anon", (), {"is_authenticated": False})()

    middleware = TenantMiddleware(lambda req: req)
    middleware(request)

    assert request.tenant is None
    # Le contexte est réinitialisé après la requête
    assert get_current_tenant() is None


@pytest.mark.django_db
def test_middleware_sets_tenant_from_user():
    tenant = Tenant.objects.create(name="Atelier Test")
    request = RequestFactory().get("/")
    request.user = type(
        "FakeUser", (), {"is_authenticated": True, "tenant": tenant}
    )()

    observed = {}

    def view(req):
        observed["tenant"] = get_current_tenant()
        return req

    middleware = TenantMiddleware(view)
    response = middleware(request)

    assert response.tenant == tenant
    assert observed["tenant"] == tenant
    assert get_current_tenant() is None  # nettoyé


@pytest.mark.django_db
def test_middleware_cleanup_on_exception():
    tenant = Tenant.objects.create(name="Atelier X")
    request = RequestFactory().get("/")
    request.user = type(
        "FakeUser", (), {"is_authenticated": True, "tenant": tenant}
    )()

    def exploding_view(req):
        raise RuntimeError("boom")

    middleware = TenantMiddleware(exploding_view)
    with pytest.raises(RuntimeError):
        middleware(request)
    assert get_current_tenant() is None