"""Contrôle d'accès au back-office SaaS."""

from __future__ import annotations

from django.contrib.auth.mixins import AccessMixin
from django.core.exceptions import PermissionDenied


class SaaSAdminRequiredMixin(AccessMixin):
    """Réserve l'accès à l'équipe éditeur (is_saas_admin=True).

    Non authentifié → redirection vers le login.
    Authentifié non éditeur → 403 (PermissionDenied).
    """

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not getattr(request.user, "is_saas_admin", False):
            raise PermissionDenied(
                "Accès réservé à l'équipe éditeur d'AtelierPro."
            )
        return super().dispatch(request, *args, **kwargs)