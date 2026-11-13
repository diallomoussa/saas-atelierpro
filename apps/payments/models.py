"""Modèles de l'app payments : Payment et Expense."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse

from apps.core.models import TenantAwareModel
from apps.core.validators import validate_positive_amount
from apps.orders.models import Order


class Payment(TenantAwareModel):
    """Paiement (partiel ou total) d'une commande."""

    class Method(models.TextChoices):
        CASH = "cash", "Espèces"
        MOBILE_MONEY = "mobile_money", "Mobile Money"
        BANK = "bank", "Virement bancaire"
        OTHER = "other", "Autre"

    order = models.ForeignKey(
        Order, on_delete=models.PROTECT, related_name="payments", verbose_name="commande"
    )
    amount = models.DecimalField(
        "montant", max_digits=12, decimal_places=2, validators=[validate_positive_amount]
    )
    method = models.CharField(
        "mode de paiement", max_length=20, choices=Method.choices, default=Method.CASH
    )
    payment_date = models.DateField("date", auto_now_add=True)
    reference = models.CharField("référence", max_length=100, blank=True)
    received_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments_received",
        verbose_name="reçu par",
    )

    class Meta:
        verbose_name = "paiement"
        verbose_name_plural = "paiements"
        ordering = ["-payment_date", "-id"]
        indexes = [
            models.Index(fields=["tenant", "payment_date"]),
            models.Index(fields=["tenant", "order"]),
        ]

    def __str__(self) -> str:
        return f"{self.amount} FCFA — {self.order.reference}"

    def save(self, *args, **kwargs):
        if self.order_id and not self.tenant_id:
            self.tenant_id = self.order.tenant_id
        super().save(*args, **kwargs)

    def get_absolute_url(self) -> str:
        return reverse("payments:receipt", kwargs={"pk": self.pk})


class Expense(TenantAwareModel):
    """Dépense de l'atelier."""

    class Category(models.TextChoices):
        FABRIC = "fabric", "Tissu et matières"
        SALARY = "salary", "Salaires"
        RENT = "rent", "Loyer"
        UTILITIES = "utilities", "Eau, électricité"
        TRANSPORT = "transport", "Transport"
        OTHER = "other", "Autre"

    category = models.CharField(
        "catégorie", max_length=20, choices=Category.choices, default=Category.OTHER
    )
    amount = models.DecimalField(
        "montant", max_digits=12, decimal_places=2, validators=[validate_positive_amount]
    )
    expense_date = models.DateField("date", auto_now_add=True)
    description = models.CharField("description", max_length=255)
    receipt_file = models.FileField(
        "justificatif", upload_to="expenses/", blank=True, null=True
    )

    class Meta:
        verbose_name = "dépense"
        verbose_name_plural = "dépenses"
        ordering = ["-expense_date", "-id"]
        indexes = [models.Index(fields=["tenant", "expense_date"])]

    def __str__(self) -> str:
        return f"{self.amount} FCFA — {self.get_category_display()}"