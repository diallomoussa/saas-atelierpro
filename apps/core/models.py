"""Modèles abstraits fondateurs du multi-tenant."""

from __future__ import annotations

from django.db import models
from django.utils import timezone

from apps.core.managers import AllTenantManager, TenantManager


class TimestampedModel(models.Model):
    """Modèle abstrait ajoutant les horodatages created_at / updated_at."""

    created_at = models.DateTimeField("créé le", auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField("modifié le", auto_now=True)

    class Meta:
        abstract = True


class TenantAwareModel(TimestampedModel):
    """Modèle abstrait pour tout objet appartenant à un atelier.

    Fournit :
      - une FK `tenant` (obligatoire, non éditable dans les formulaires),
      - une suppression logique (`is_deleted`, `deleted_at`),
      - deux managers : `objects` (filtré tenant) et `all_objects` (admin SaaS).

    Tous les modèles métier (clients, commandes, mesures, paiements, stocks,
    employés, notifications...) DOIVENT hériter de cette classe.
    """

    tenant = models.ForeignKey(
        "tenants.Tenant",
        on_delete=models.CASCADE,
        related_name="%(app_label)s_%(class)s_set",
        editable=False,
        verbose_name="atelier",
    )
    is_deleted = models.BooleanField("supprimé", default=False, db_index=True)
    deleted_at = models.DateTimeField("supprimé le", null=True, blank=True)

    objects = TenantManager()
    all_objects = AllTenantManager()

    class Meta:
        abstract = True

    def soft_delete(self) -> None:
        """Marque l'objet comme supprimé sans le retirer de la base."""
        self.is_deleted = True
        self.deleted_at = timezone.now()
        self.save(update_fields=["is_deleted", "deleted_at", "updated_at"])

    def restore(self) -> None:
        """Annule une suppression logique."""
        self.is_deleted = False
        self.deleted_at = None
        self.save(update_fields=["is_deleted", "deleted_at", "updated_at"])