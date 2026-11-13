"""Managers ORM pour l'isolation multi-tenant."""

from __future__ import annotations

from typing import TYPE_CHECKING

from django.db import models

from apps.core.context import get_current_tenant

if TYPE_CHECKING:  # pragma: no cover
    from django.db.models import QuerySet


class AllTenantManager(models.Manager):
    """Manager retournant tous les objets, sans filtre de tenant.

    Réservé aux opérations d'administration SaaS, migrations et tests.
    Ne JAMAIS utiliser dans une vue destinée à un atelier.
    """


class TenantManager(models.Manager):
    """Manager filtrant automatiquement par tenant courant.

    Comportement :
      - Si un tenant est défini dans le contexte : retourne uniquement
        les objets de ce tenant (exclut les objets supprimés logiquement).
      - Si aucun tenant n'est défini : retourne un QuerySet vide.
        Cela protège contre les fuites de données en cas d'oubli de
        contexte tenant (fail-safe).
    """

    def get_queryset(self) -> "QuerySet":
        qs = super().get_queryset()
        tenant = get_current_tenant()
        if tenant is None:
            return qs.none()
        qs = qs.filter(tenant=tenant)
        # Filtre soft-delete si le modèle possède le champ.
        if any(f.name == "is_deleted" for f in qs.model._meta.get_fields()):
            qs = qs.filter(is_deleted=False)
        return qs