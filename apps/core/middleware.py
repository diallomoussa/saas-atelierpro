"""Middlewares du projet : tenant + en-têtes de sécurité."""

from __future__ import annotations

from typing import TYPE_CHECKING, Callable, Optional

from django.conf import settings

from apps.core.context import reset_current_tenant, set_current_tenant

if TYPE_CHECKING:  # pragma: no cover
    from django.http import HttpRequest, HttpResponse
    from apps.tenants.models import Tenant


class TenantMiddleware:
    """Détermine le tenant courant pour chaque requête.

    (Identique à l'Étape 2 — conservé tel quel.)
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


class ContentSecurityPolicyMiddleware:
    """Ajoute un en-tête Content-Security-Policy en production.

    En développement (DEBUG=True), aucun en-tête n'est ajouté :
    debug-toolbar et les scripts inline de dev ne sont pas compatibles
    avec une CSP stricte.

    Note : `script-src` tolère `'unsafe-inline'` au MVP à cause d'un
    script inline dans base_saas_admin.html. Migration vers un fichier
    externe prévue en V1.x (documentée dans docs/security.md).
    """

    CSP_VALUE = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline'; "
        "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "font-src 'self' data:; "
        "connect-src 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    )

    def __init__(self, get_response: Callable[["HttpRequest"], "HttpResponse"]):
        self.get_response = get_response

    def __call__(self, request: "HttpRequest") -> "HttpResponse":
        response = self.get_response(request)
        if not settings.DEBUG and not response.has_header("Content-Security-Policy"):
            response["Content-Security-Policy"] = self.CSP_VALUE
        return response