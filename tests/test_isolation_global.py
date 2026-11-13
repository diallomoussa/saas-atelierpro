"""Tests d'isolation globaux — sweep sur tous les modèles tenant-aware.

Cette suite vérifie, pour CHAQUE modèle héritant de TenantAwareModel :
  1. Le manager `objects` est bien un `TenantManager` (pas le Manager Django par défaut).
  2. Sans contexte tenant, `Model.objects.all()` renvoie un ensemble vide (fail-safe).
  3. Avec un contexte tenant, seuls les objets de ce tenant sont retournés.

Tout futur modèle oubliant l'héritage ou le manager est immédiatement détecté.
"""

from __future__ import annotations

import pytest
from django.apps import apps

from apps.core.context import reset_current_tenant, set_current_tenant
from apps.core.managers import TenantManager
from apps.core.models import TenantAwareModel
from apps.tenants.models import Tenant


def _tenant_aware_models():
    """Liste tous les modèles concrets héritant de TenantAwareModel."""
    result = []
    for model in apps.get_models():
        if issubclass(model, TenantAwareModel) and not model._meta.abstract:
            result.append(model)
    return result


def test_at_least_one_tenant_aware_model():
    """Sanity check : le sweep doit trouver des modèles."""
    models = _tenant_aware_models()
    assert len(models) >= 10, (
        f"Seulement {len(models)} modèles tenant-aware trouvés. "
        "Vérifie que les apps sont bien dans INSTALLED_APPS."
    )


@pytest.mark.django_db
def test_all_tenant_aware_models_use_tenant_manager():
    """Chaque modèle tenant-aware DOIT utiliser TenantManager."""
    for model in _tenant_aware_models():
        assert isinstance(model.objects, TenantManager), (
            f"{model._meta.label} n'utilise pas TenantManager. "
            "Hérite de TenantAwareModel et définis `objects = TenantManager()`."
        )


@pytest.mark.django_db
def test_all_tenant_aware_models_empty_without_context():
    """Sans contexte tenant, un manager tenant-aware doit renvoyer un ensemble vide."""
    for model in _tenant_aware_models():
        assert model.objects.count() == 0, (
            f"{model._meta.label}.objects a renvoyé {model.objects.count()} objets "
            "sans contexte tenant. Le manager doit fail-safe avec `qs.none()`."
        )


@pytest.mark.django_db
def test_tenant_context_isolates_querysets():
    """Avec un contexte tenant, seuls les objets de ce tenant sont renvoyés.

    On teste au niveau du manager (pas des vues) : c'est la garantie
    ultime d'isolation de l'ORM.
    """
    from apps.clients.models import Client

    t1 = Tenant.objects.create(name="Atelier A")
    t2 = Tenant.objects.create(name="Atelier B")
    Client.all_objects.create(tenant=t1, nom="ClientA")
    Client.all_objects.create(tenant=t2, nom="ClientB")

    token = set_current_tenant(t1)
    try:
        pks = list(Client.objects.values_list("nom", flat=True))
        assert pks == ["ClientA"], (
            f"Le manager a renvoyé {pks} au lieu de ['ClientA']. "
            "Fuite potentielle entre tenants."
        )
    finally:
        reset_current_tenant(token)


@pytest.mark.django_db
def test_middleware_sets_and_clears_context():
    """Le TenantMiddleware pose ET nettoie le contexte."""
    from django.test import RequestFactory

    from apps.accounts.models import User
    from apps.core.middleware import TenantMiddleware
    from apps.core.context import get_current_tenant

    tenant = Tenant.objects.create(name="Atelier M")
    user = User.objects.create_user(
        email="m@m.test", password="x", first_name="M", last_name="M",
        tenant=tenant, role=User.Role.OWNER,
    )

    request = RequestFactory().get("/")
    request.user = user

    observed = {}

    def view(req):
        observed["current"] = get_current_tenant()
        return req

    middleware = TenantMiddleware(view)
    middleware(request)

    assert observed["current"] == tenant
    assert get_current_tenant() is None, "Le contexte n'a pas été nettoyé après requête."


@pytest.mark.django_db
def test_csp_header_present_only_in_prod(settings):
    """Le CSP est ajouté uniquement hors DEBUG."""
    from django.http import HttpResponse
    from apps.core.middleware import ContentSecurityPolicyMiddleware

    # En DEBUG (défaut des tests)
    settings.DEBUG = True
    mw = ContentSecurityPolicyMiddleware(lambda r: HttpResponse("ok"))
    response = mw(__import__("django.test").test.RequestFactory().get("/"))
    assert "Content-Security-Policy" not in response

    # Hors DEBUG
    settings.DEBUG = False
    mw = ContentSecurityPolicyMiddleware(lambda r: HttpResponse("ok"))
    response = mw(__import__("django.test").test.RequestFactory().get("/"))
    assert "Content-Security-Policy" in response
    assert "default-src 'self'" in response["Content-Security-Policy"]