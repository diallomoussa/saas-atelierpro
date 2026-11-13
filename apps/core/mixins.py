"""Mixins pour les vues basées classes."""

from __future__ import annotations

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied


class TenantRequiredMixin(LoginRequiredMixin):
    """Exige un utilisateur authentifié et un tenant résolu."""

    def dispatch(self, request, *args, **kwargs):
        if getattr(request, "tenant", None) is None:
            raise PermissionDenied("Aucun atelier associé à cette requête.")
        return super().dispatch(request, *args, **kwargs)


class RoleRequiredMixin(TenantRequiredMixin):
    """Exige un rôle parmi `allowed_roles`."""

    allowed_roles: tuple[str, ...] = ()

    def dispatch(self, request, *args, **kwargs):
        user_role = getattr(request.user, "role", None)
        if user_role not in self.allowed_roles:
            raise PermissionDenied("Rôle insuffisant pour cette action.")
        return super().dispatch(request, *args, **kwargs)