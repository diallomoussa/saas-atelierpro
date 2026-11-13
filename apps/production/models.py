"""Modèles de l'app production : ProductionStage et ProductionProgress."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import TenantAwareModel
from apps.orders.models import Order


class ProductionStage(TenantAwareModel):
    """Étape de production configurable par atelier (ex. Découpe, Couture)."""

    name = models.CharField("nom", max_length=80)
    order = models.PositiveIntegerField("ordre d'affichage", default=0)
    is_active = models.BooleanField("active", default=True, db_index=True)

    class Meta:
        verbose_name = "étape de production"
        verbose_name_plural = "étapes de production"
        ordering = ["order", "name"]
        unique_together = [("tenant", "name")]
        indexes = [models.Index(fields=["tenant", "is_active", "order"])]

    def __str__(self) -> str:
        return self.name


class ProductionProgress(TenantAwareModel):
    """Suivi d'une étape de production pour une commande donnée."""

    class Status(models.TextChoices):
        PENDING = "pending", "En attente"
        IN_PROGRESS = "in_progress", "En cours"
        DONE = "done", "Terminée"

    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name="production_progress",
        verbose_name="commande",
    )
    stage = models.ForeignKey(
        ProductionStage,
        on_delete=models.PROTECT,
        related_name="progress_entries",
        verbose_name="étape",
    )
    status = models.CharField(
        "statut",
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    started_at = models.DateTimeField("démarrée le", null=True, blank=True)
    completed_at = models.DateTimeField("terminée le", null=True, blank=True)
    assigned_to = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_production_tasks",
        verbose_name="assignée à",
    )
    assigned_employee = models.ForeignKey(
        "employees.Employee",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="production_tasks",
        verbose_name="employé assigné",
    )
    notes = models.TextField("notes", blank=True)

    class Meta:
        verbose_name = "progression de production"
        verbose_name_plural = "progressions de production"
        ordering = ["stage__order", "id"]
        unique_together = [("tenant", "order", "stage")]
        indexes = [
            models.Index(fields=["tenant", "order"]),
            models.Index(fields=["tenant", "status"]),
        ]

    def __str__(self) -> str:
        return f"{self.order.reference} — {self.stage.name} ({self.get_status_display()})"

    def save(self, *args, **kwargs):
        if self.order_id and not self.tenant_id:
            self.tenant_id = self.order.tenant_id
        super().save(*args, **kwargs)

    def start(self) -> None:
        """Passe l'étape en cours (idempotent si déjà in_progress/done)."""
        if self.status != self.Status.PENDING:
            return
        self.status = self.Status.IN_PROGRESS
        self.started_at = timezone.now()
        self.save(update_fields=["status", "started_at", "updated_at"])

    def complete(self) -> None:
        """Marque l'étape terminée (démarre automatiquement si pending)."""
        if self.status == self.Status.DONE:
            return
        if self.status == self.Status.PENDING:
            self.started_at = timezone.now()
        self.status = self.Status.DONE
        self.completed_at = timezone.now()
        self.save(update_fields=["status", "started_at", "completed_at", "updated_at"])