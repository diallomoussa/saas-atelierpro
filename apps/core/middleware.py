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

class SubscriptionMiddleware:
    """Bloque les ateliers dont l'essai a expiré ou dont l'abonnement
    n'est plus valide.

    Désactivé si SUBSCRIPTION_ENFORCEMENT_ENABLED=False (cas du dev).

    Exemptions (toujours accessibles même si expiré) :
      - /accounts/login/, logout, signup, reset password
      - /subscription-expired/ (page de blocage)
      - /settings/subscription/ (page "Mon abonnement")
      - /saas-admin/ (console éditeur)
      - /admin/ (Django admin)
      - /static/, /media/
      - /catalog/boutique/ (vitrine publique)
      - /__debug__/ (debug toolbar)

    Logique de validation :
      - Abonnement ACTIVE → OK
      - Abonnement TRIAL non expiré → OK
      - Tout le reste → redirection vers /subscription-expired/
    """

    EXEMPT_PREFIXES = (
        "/accounts/login/",
        "/accounts/logout/",
        "/accounts/signup/",
        "/accounts/password-reset/",
        "/subscription-expired/",
        "/settings/subscription/",
        "/saas-admin/",
        "/admin/",
        "/static/",
        "/media/",
        "/catalog/boutique/",
        "/__debug__/",
    )

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Skip si l'enforcement est désactivé (dev)
        from django.conf import settings as django_settings

        if not getattr(django_settings, "SUBSCRIPTION_ENFORCEMENT_ENABLED", True):
            return self.get_response(request)

        # Skip si anonyme
        if not getattr(request.user, "is_authenticated", False):
            return self.get_response(request)

        # Skip si super admin SaaS
        if getattr(request.user, "is_saas_admin", False):
            return self.get_response(request)

        # Skip si pas de tenant
        tenant = getattr(request, "tenant", None)
        if tenant is None:
            return self.get_response(request)

        # Skip si le path est exempté
        path = request.path
        for prefix in self.EXEMPT_PREFIXES:
            if path.startswith(prefix):
                return self.get_response(request)

        # Vérifier l'abonnement
        from apps.tenants.models import Subscription

        sub = tenant.current_subscription
        is_valid = False
        if sub is not None:
            if sub.status == Subscription.Status.ACTIVE:
                is_valid = True
            elif (
                sub.status == Subscription.Status.TRIAL
                and not sub.is_trial_expired
            ):
                is_valid = True

        if not is_valid:
            from django.shortcuts import redirect

            return redirect("subscription_expired")

        return self.get_response(request)