"""Modèle Notification."""

from __future__ import annotations

from django.conf import settings
from django.db import models
from django.utils import timezone

from apps.core.models import TenantAwareModel


class Notification(TenantAwareModel):
    """Notification adressée à un utilisateur d'un atelier.

    Une notification est unique par couple (recipient, type, source).
    La déduplication est gérée côté service (`generate_notifications`) :
    on ne recrée pas une notification identique non lue.
    """

    class Type(models.TextChoices):
        ORDER_OVERDUE = "order_overdue", "Commande en retard"
        DELIVERY_SOON = "delivery_soon", "Livraison imminente"
        PAYMENT_PENDING = "payment_pending", "Solde à régler"
        STOCK_LOW = "stock_low", "Stock critique"
        TASK_ASSIGNED = "task_assigned", "Tâche assignée"
        INFO = "info", "Information"

    class Priority(models.TextChoices):
        INFO = "info", "Info"
        WARNING = "warning", "Attention"
        DANGER = "danger", "Critique"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
        verbose_name="destinataire",
    )
    notification_type = models.CharField(
        "type", max_length=30, choices=Type.choices, db_index=True
    )
    priority = models.CharField(
        "priorité", max_length=10, choices=Priority.choices, default=Priority.INFO
    )
    title = models.CharField("titre", max_length=150)
    message = models.TextField("message", blank=True)
    link = models.CharField(
        "lien", max_length=255, blank=True, help_text="URL interne de l'élément concerné."
    )
    source_type = models.CharField("type de source", max_length=30, blank=True)
    source_id = models.CharField("identifiant de source", max_length=64, blank=True)
    is_read = models.BooleanField("lue", default=False, db_index=True)
    read_at = models.DateTimeField("lue le", null=True, blank=True)

    class Meta:
        verbose_name = "notification"
        verbose_name_plural = "notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["tenant", "recipient", "is_read", "-created_at"]),
        ]

    def __str__(self) -> str:
        return f"[{self.get_notification_type_display()}] {self.title} → {self.recipient}"

    def save(self, *args, **kwargs):
        if self.recipient_id and not self.tenant_id:
            self.tenant_id = self.recipient.tenant_id
        super().save(*args, **kwargs)

    def mark_read(self) -> None:
        if self.is_read:
            return
        self.is_read = True
        self.read_at = timezone.now()
        self.save(update_fields=["is_read", "read_at", "updated_at"])