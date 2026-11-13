"""Modèles de l'app measurements : types de vêtements et fiches de mesures."""

from __future__ import annotations

from django.db import models
from django.urls import reverse

from apps.clients.models import Client
from apps.core.models import TenantAwareModel


class GarmentType(TenantAwareModel):
    """Type de vêtement configurable par atelier (Chemise, Pantalon, etc.).

    `fields_schema` est une liste de dictionnaires :
        [{"key": "poitrine", "label": "Poitrine", "unit": "cm"}, ...]

    La clé (`key`) doit être unique au sein du schéma et stable dans le
    temps (utilisée comme clé dans `Measurement.values`).
    """

    name = models.CharField("nom", max_length=80)
    fields_schema = models.JSONField(
        "schéma des champs",
        default=list,
        help_text="Liste de {key, label, unit}.",
    )
    order = models.PositiveIntegerField("ordre d'affichage", default=0)

    class Meta:
        verbose_name = "type de vêtement"
        verbose_name_plural = "types de vêtements"
        ordering = ["order", "name"]
        unique_together = [("tenant", "name")]

    def __str__(self) -> str:
        return self.name

    @property
    def field_count(self) -> int:
        return len(self.fields_schema or [])


class Measurement(TenantAwareModel):
    """Fiche de mesures d'un client pour un type de vêtement.

    Chaque nouvelle prise crée une nouvelle `version`. La fiche précédente
    est conservée (historique). Les valeurs sont stockées dans `values`
    (dict JSON : {"poitrine": "102", "taille": "88", ...}).
    """

    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name="measurements",
        verbose_name="client",
    )
    garment_type = models.ForeignKey(
        GarmentType,
        on_delete=models.PROTECT,
        related_name="measurements",
        verbose_name="type de vêtement",
    )
    version = models.PositiveIntegerField("version", default=1)
    values = models.JSONField("valeurs", default=dict)
    notes = models.TextField("notes", blank=True)

    class Meta:
        verbose_name = "fiche de mesures"
        verbose_name_plural = "fiches de mesures"
        ordering = ["-created_at"]
        unique_together = [("tenant", "client", "garment_type", "version")]
        indexes = [
            models.Index(fields=["tenant", "client"]),
            models.Index(fields=["tenant", "garment_type"]),
        ]

    def __str__(self) -> str:
        return f"{self.client.get_full_name()} — {self.garment_type.name} (v{self.version})"

    def get_absolute_url(self) -> str:
        return reverse("measurements:detail", kwargs={"pk": self.pk})

    def summary(self) -> str:
        """Résumé court pour l'affichage en liste."""
        items = []
        for field in self.garment_type.fields_schema or []:
            key = field.get("key")
            label = field.get("label", key)
            value = self.values.get(key) if self.values else None
            if value not in (None, ""):
                items.append(f"{label} {value}")
        return " · ".join(items) if items else "—"