"""Décorateurs d'accès pour les vues fonctionnelles."""

from __future__ import annotations

from functools import wraps
from typing import Callable

from django.core.exceptions import PermissionDenied


def tenant_required(view_func: Callable) -> Callable:
    """Impose qu'un tenant soit résolu pour cette vue."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if getattr(request, "tenant", None) is None:
            raise PermissionDenied("Aucun atelier associé à cette requête.")
        return view_func(request, *args, **kwargs)

    return _wrapped


def role_required(*allowed_roles: str) -> Callable[[Callable], Callable]:
    """Impose un rôle parmi `allowed_roles` (l'utilisateur doit être authentifié)."""

    def decorator(view_func: Callable) -> Callable:
        @wraps(view_func)
        def _wrapped(request, *args, **kwargs):
            user = getattr(request, "user", None)
            if user is None or not getattr(user, "is_authenticated", False):
                raise PermissionDenied("Authentification requise.")
            user_role = getattr(user, "role", None)
            if user_role not in allowed_roles:
                raise PermissionDenied("Rôle insuffisant pour cette action.")
            return view_func(request, *args, **kwargs)

        return _wrapped

    return decorator