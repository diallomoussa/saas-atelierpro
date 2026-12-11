"""Modèles de l'app orders : Order et OrderItem."""

from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

from django.db import models
from django.urls import reverse
from django.utils import timezone

from apps.clients.models import Client
from apps.core.models import TenantAwareModel
from apps.measurements.models import Measurement


class Order(TenantAwareModel):
    """Commande d'un client d'atelier."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Brouillon"
        CONFIRMED = "confirmed", "Confirmée"
        IN_PRODUCTION = "in_production", "En production"
        COMPLETED = "completed", "Terminée"
        DELIVERED = "delivered", "Livrée"
        CANCELLED = "cancelled", "Annulée"

    class Priority(models.TextChoices):
        LOW = "low", "Basse"
        NORMAL = "normal", "Normale"
        HIGH = "high", "Haute"
        URGENT = "urgent", "Urgente"

    reference = models.CharField("référence", max_length=30, db_index=True)
    client = models.ForeignKey(
        Client, on_delete=models.PROTECT, related_name="orders", verbose_name="client"
    )
    status = models.CharField(
        "statut", max_length=20, choices=Status.choices, default=Status.DRAFT, db_index=True
    )
    priority = models.CharField(
        "priorité", max_length=10, choices=Priority.choices, default=Priority.NORMAL
    )
    order_date = models.DateField("date de commande", default=timezone.localdate)
    delivery_date = models.DateField("date de livraison prévue", null=True, blank=True)
    notes = models.TextField("notes", blank=True)
    public_token = models.UUIDField(
        "token public",
        default=uuid4,
        editable=False,
        unique=True,
        help_text="Lien public de suivi client (sans authentification).",
    )
    total_amount = models.DecimalField(
        "montant total", max_digits=12, decimal_places=2, default=Decimal("0")
    )

    class Meta:
        verbose_name = "commande"
        verbose_name_plural = "commandes"
        ordering = ["-created_at"]
        unique_together = [("tenant", "reference")]
        indexes = [
            models.Index(fields=["tenant", "status"]),
            models.Index(fields=["tenant", "order_date"]),
        ]

    def __str__(self) -> str:
        return f"{self.reference} — {self.client.get_full_name()}"

    @property
    def whatsapp_url_ready(self) -> str:
        """URL wa.me pour le message « commande prête »."""
        from apps.core.whatsapp import build_order_whatsapp_url
        return build_order_whatsapp_url(self, "ready")

    @property
    def whatsapp_url_balance(self) -> str:
        """URL wa.me pour le rappel de solde."""
        from apps.core.whatsapp import build_order_whatsapp_url
        return build_order_whatsapp_url(self, "balance")

    @property
    def whatsapp_url_confirmed(self) -> str:
        """URL wa.me pour la confirmation de commande."""
        from apps.core.whatsapp import build_order_whatsapp_url
        return build_order_whatsapp_url(self, "confirmed")

    @property
    def public_url(self) -> str:
        return reverse("public_order_tracking", kwargs={"token": str(self.public_token)})

    def get_absolute_url(self) -> str:
        return reverse("orders:detail", kwargs={"pk": self.pk})

    def recalculate_total(self) -> None:
        """Met à jour le total à partir des lignes.

        Utilise `OrderItem.all_objects` (non filtré par contexte tenant) :
        la commande `self` est déjà tenant-scopée, ses items le sont donc
        par construction. Le related manager `self.items` utilise
        `TenantManager`, qui renvoie un QuerySet vide hors middleware
        (ex. tests unitaires, tâches de fond).
        """
        total = sum(
            (
                item.line_total
                for item in OrderItem.all_objects.filter(order=self, is_deleted=False)
            ),
            Decimal("0"),
        )
        self.total_amount = total
        self.save(update_fields=["total_amount", "updated_at"])

    @property
    def is_overdue(self) -> bool:
        if not self.delivery_date:
            return False
        return (
            self.status not in {self.Status.DELIVERED, self.Status.CANCELLED}
            and self.delivery_date < timezone.localdate()
        )

    @property
    def advance_amount(self) -> Decimal:
        """Somme des paiements non supprimés."""
        from apps.payments.models import Payment
        from django.db.models import Sum

        total = Payment.all_objects.filter(
            order=self, is_deleted=False
        ).aggregate(total=Sum("amount"))["total"]
        return total or Decimal("0")

    @property
    def balance_due(self) -> Decimal:
        """Solde restant à payer."""
        return self.total_amount - self.advance_amount


class OrderItem(TenantAwareModel):
    """Ligne de commande."""

    order = models.ForeignKey(
        Order, on_delete=models.CASCADE, related_name="items", verbose_name="commande"
    )
    description = models.CharField("description", max_length=255)
    quantity = models.PositiveIntegerField("quantité", default=1)
    unit_price = models.DecimalField("prix unitaire", max_digits=12, decimal_places=2)
    measurement = models.ForeignKey(
        Measurement,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="order_items",
        verbose_name="mesures associées",
    )

    def save(self, *args, **kwargs):
        """Déduit le tenant de la commande parente.

        Le formset `inlineformset_factory` crée des `OrderItem` sans
        renseigner `tenant` (champ non-éditable). Comme `OrderItem`
        hérite de `TenantAwareModel`, la colonne est NOT NULL.
        On déduit donc `tenant_id` de `self.order` (déjà chargé dans
        le formset, aucun coût de requête supplémentaire).
        """
        if self.order_id and not self.tenant_id:
            self.tenant_id = self.order.tenant_id
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "ligne de commande"
        verbose_name_plural = "lignes de commande"
        ordering = ["id"]

    def __str__(self) -> str:
        return f"{self.description} x{self.quantity}"

    @property
    def line_total(self) -> Decimal:
        return self.quantity * self.unit_price