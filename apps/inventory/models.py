"""Modèles de l'app inventory : Supplier, StockItem, StockMovement."""

from __future__ import annotations

from decimal import Decimal

from django.conf import settings
from django.db import models
from django.urls import reverse

from apps.core.models import TenantAwareModel


class Supplier(TenantAwareModel):
    """Fournisseur d'un atelier."""

    name = models.CharField("nom", max_length=150)
    phone = models.CharField("téléphone", max_length=30, blank=True)
    email = models.EmailField("email", blank=True)
    address = models.TextField("adresse", blank=True)
    notes = models.TextField("notes", blank=True)

    class Meta:
        verbose_name = "fournisseur"
        verbose_name_plural = "fournisseurs"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class StockItem(TenantAwareModel):
    """Article en stock (tissu, fil, bouton, etc.)."""

    class Category(models.TextChoices):
        FABRIC = "fabric", "Tissu"
        THREAD = "thread", "Fil"
        BUTTON = "button", "Bouton"
        ZIPPER = "zipper", "Fermeture"
        ACCESSORY = "accessory", "Accessoire"
        OTHER = "other", "Autre"

    class Unit(models.TextChoices):
        METER = "m", "Mètre"
        PIECE = "pcs", "Pièce"
        ROLL = "roll", "Rouleau"
        SPOOL = "spool", "Bobine"

    name = models.CharField("nom", max_length=150)
    category = models.CharField(
        "catégorie", max_length=20, choices=Category.choices, default=Category.FABRIC
    )
    unit = models.CharField(
        "unité", max_length=10, choices=Unit.choices, default=Unit.METER
    )
    quantity = models.DecimalField(
        "quantité en stock", max_digits=12, decimal_places=2, default=Decimal("0")
    )
    threshold_alert = models.DecimalField(
        "seuil d'alerte",
        max_digits=12,
        decimal_places=2,
        default=Decimal("0"),
        help_text="Alerte si quantité ≤ seuil.",
    )
    max_quantity = models.DecimalField(
        "stock maximum",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Alerte si quantité ≥ maximum.",
    )
    purchase_price = models.DecimalField(
        "prix d'achat unitaire",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
    )
    supplier = models.ForeignKey(
        Supplier,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="items",
        verbose_name="fournisseur préféré",
    )
    notes = models.TextField("notes", blank=True)

    @property
    def total_value(self):
        """Valeur totale du stock (quantité × prix d'achat)."""
        from decimal import Decimal
        if self.purchase_price is None:
            return Decimal("0")
        return self.quantity * self.purchase_price

    class Meta:
        verbose_name = "article en stock"
        verbose_name_plural = "articles en stock"
        ordering = ["name"]
        unique_together = [("tenant", "name")]
        indexes = [
            models.Index(fields=["tenant", "category"]),
            models.Index(fields=["tenant", "quantity"]),
        ]

    def __str__(self) -> str:
        return self.name

    def get_absolute_url(self) -> str:
        return reverse("inventory:item_detail", kwargs={"pk": self.pk})

    @property
    def is_low_stock(self) -> bool:
        return self.quantity <= self.threshold_alert


class StockMovement(TenantAwareModel):
    """Mouvement de stock : entrée, sortie ou ajustement."""

    class Type(models.TextChoices):
        IN = "in", "Entrée"
        OUT = "out", "Sortie"
        ADJUSTMENT = "adjustment", "Ajustement"

    stock_item = models.ForeignKey(
        StockItem,
        on_delete=models.CASCADE,
        related_name="movements",
        verbose_name="article",
    )
    movement_type = models.CharField(
        "type", max_length=20, choices=Type.choices, default=Type.IN
    )
    quantity = models.DecimalField(
        "quantité",
        max_digits=12,
        decimal_places=2,
        help_text="Positive pour entrée/ajustement positif, négative pour sortie/ajustement négatif.",
    )
    unit_price = models.DecimalField(
        "prix unitaire",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Prix unitaire au moment du mouvement.",
    )
    reason = models.CharField("motif", max_length=255, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
        verbose_name="enregistré par",
    )
    unit_purchase_price = models.DecimalField(
        "prix d'achat unitaire (FCFA)",
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        help_text="Prix d'achat au moment du mouvement (pour les entrées).",
    )
    expense = models.ForeignKey(
        "payments.Expense",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="stock_movements",
        verbose_name="dépense liée",
        help_text="Dépense comptable générée automatiquement à l'achat.",
    )

    @property
    def total_price(self):
        """Valeur totale du mouvement (|quantité| × prix unitaire)."""
        from decimal import Decimal
        if self.unit_price is None:
            return Decimal("0")
        return abs(self.quantity) * self.unit_price

    class Meta:
        verbose_name = "mouvement de stock"
        verbose_name_plural = "mouvements de stock"
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["tenant", "stock_item", "created_at"])]

    def __str__(self) -> str:
        sign = "+" if self.quantity >= 0 else ""
        return f"{self.get_movement_type_display()} {sign}{self.quantity} — {self.stock_item.name}"

    def save(self, *args, **kwargs):
        if self.stock_item_id and not self.tenant_id:
            self.tenant_id = self.stock_item.tenant_id
        super().save(*args, **kwargs)