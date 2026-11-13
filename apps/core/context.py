"""Stockage du tenant courant via contextvars.

Ce module fournit les primitives permettant au TenantManager de filtrer
automatiquement les requêtes par atelier (tenant).

Utilisation :
    token = set_current_tenant(tenant)
    try:
        ...
    finally:
        reset_current_tenant(token)

Le middleware TenantMiddleware s'occupe de cette gestion pour chaque requête.
"""

from __future__ import annotations

import contextvars
from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:  # pragma: no cover
    from apps.tenants.models import Tenant


_current_tenant: contextvars.ContextVar[Optional["Tenant"]] = contextvars.ContextVar(
    "current_tenant", default=None
)


def set_current_tenant(tenant: Optional["Tenant"]) -> contextvars.Token:
    """Définit le tenant courant. Retourne un token pour restauration."""
    return _current_tenant.set(tenant)


def reset_current_tenant(token: contextvars.Token) -> None:
    """Restaure l'état précédent du tenant courant."""
    _current_tenant.reset(token)


def get_current_tenant() -> Optional["Tenant"]:
    """Retourne le tenant courant, ou None si non défini."""
    return _current_tenant.get()