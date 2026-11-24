"""Modèles de l'app payments : Payment et Expense."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils import timezone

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
    treasury_account = models.ForeignKey(
        "payments.TreasuryAccount",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="payments",
        verbose_name="compte de trésorerie",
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
    treasury_account = models.ForeignKey(
        "payments.TreasuryAccount",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
        verbose_name="compte de trésorerie",
    )

    class Meta:
        verbose_name = "dépense"
        verbose_name_plural = "dépenses"
        ordering = ["-expense_date", "-id"]
        indexes = [models.Index(fields=["tenant", "expense_date"])]

    def __str__(self) -> str:
        return f"{self.amount} FCFA — {self.get_category_display()}"

class TreasuryAccount(TenantAwareModel):
    """Compte de trésorerie (caisse, Mobile Money, banque, etc.)."""

    class Type(models.TextChoices):
        CASH = "cash", "Espèces"
        MOBILE_MONEY = "mobile_money", "Mobile Money"
        BANK = "bank", "Banque"
        OTHER = "other", "Autre"

    name = models.CharField("nom du compte", max_length=100)
    account_type = models.CharField(
        "type",
        max_length=20,
        choices=Type.choices,
        default=Type.CASH,
    )
    initial_balance = models.DecimalField(
        "solde initial",
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        help_text="Solde du compte à la création (facultatif).",
    )
    is_active = models.BooleanField("actif", default=True, db_index=True)
    notes = models.TextField("notes", blank=True)

    class Meta:
        verbose_name = "compte de trésorerie"
        verbose_name_plural = "comptes de trésorerie"
        ordering = ["name"]
        unique_together = [("tenant", "name")]

    def __str__(self) -> str:
        return f"{self.name} ({self.get_account_type_display()})"

    @property
    def balance(self) -> Decimal:
        """Solde actuel = solde initial + entrées − sorties + transferts reçus − transferts envoyés."""
        from django.db.models import Sum

        payments = Payment.all_objects.filter(
            treasury_account=self, is_deleted=False
        ).aggregate(s=Sum("amount"))["s"] or Decimal("0")

        expenses = Expense.all_objects.filter(
            treasury_account=self, is_deleted=False
        ).aggregate(s=Sum("amount"))["s"] or Decimal("0")

        transfers_in = TreasuryTransfer.all_objects.filter(
            to_account=self, is_deleted=False
        ).aggregate(s=Sum("amount"))["s"] or Decimal("0")

        transfers_out = TreasuryTransfer.all_objects.filter(
            from_account=self, is_deleted=False
        ).aggregate(s=Sum("amount"))["s"] or Decimal("0")

        return self.initial_balance + payments - expenses + transfers_in - transfers_out


class TreasuryTransfer(TenantAwareModel):
    """Transfert de fonds entre deux comptes de trésorerie."""

    from_account = models.ForeignKey(
        TreasuryAccount,
        on_delete=models.PROTECT,
        related_name="transfers_out",
        verbose_name="compte source",
    )
    to_account = models.ForeignKey(
        TreasuryAccount,
        on_delete=models.PROTECT,
        related_name="transfers_in",
        verbose_name="compte destination",
    )
    amount = models.DecimalField("montant", max_digits=12, decimal_places=2)
    transfer_date = models.DateField("date", default=timezone.localdate)
    notes = models.TextField("notes", blank=True)

    class Meta:
        verbose_name = "transfert interne"
        verbose_name_plural = "transferts internes"
        ordering = ["-transfer_date", "-id"]

    def __str__(self) -> str:
        return f"{self.from_account.name} → {self.to_account.name} ({self.amount} FCFA)"

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.from_account_id and self.to_account_id:
            if self.from_account_id == self.to_account_id:
                raise ValidationError(
                    "Les comptes source et destination doivent être différents."
                )
        if self.amount is not None and self.amount <= 0:
            raise ValidationError("Le montant doit être strictement positif.")