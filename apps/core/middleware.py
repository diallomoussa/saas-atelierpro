"""Middleware de résolution du tenant courant."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Optional

from apps.core.context import reset_current_tenant, set_current_tenant

if TYPE_CHECKING:  # pragma: no cover
    from django.http import HttpRequest, HttpResponse
    from apps.tenants.models import Tenant


class TenantMiddleware:
    """Détermine le tenant courant pour chaque requête.

    Stratégie MVP :
      1. Si l'utilisateur est authentifié et possède un `tenant`, on l'utilise.
      2. Sinon, tenant = None (pages publiques : accueil, login, signup...).

    Le tenant est :
      - stocké dans une variable contextuelle (lu par TenantManager),
      - attaché à `request.tenant` (lu par les vues/décorateurs).

    Le `User.tenant` sera ajouté à l'Étape 4 (accounts). En attendant,
    `getattr(user, "tenant", None)` retourne None de façon sûre.
    """

    def __init__(self, get_response: Callable[["HttpRequest"], "HttpResponse"]):
        self.get_response = get_response

    def __call__(self, request: "HttpRequest") -> "HttpResponse":
        tenant = self._resolve_tenant(request)
        request.tenant = tenant
        token = set_current_tenant(tenant)
        try:
            return self.get_response(request)
        finally:
            reset_current_tenant(token)

    def _resolve_tenant(self, request: "HttpRequest") -> Optional["Tenant"]:
        user = getattr(request, "user", None)
        if user is None or not getattr(user, "is_authenticated", False):
            return None
        return getattr(user, "tenant", None)