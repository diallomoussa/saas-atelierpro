"""Formulaires de l'app inventory."""

from __future__ import annotations

from django import forms

from apps.core.forms import BootstrapFormMixin
from apps.inventory.models import StockItem, StockMovement, Supplier


class SupplierForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ("name", "phone", "email", "address", "notes")
        widgets = {"address": forms.Textarea(attrs={"rows": 2}), "notes": forms.Textarea(attrs={"rows": 2})}


class StockItemForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = StockItem
        fields = (
            "name",
            "category",
            "unit",
            "threshold_alert",
            "purchase_price",
            "supplier",
            "notes",
        )
        labels = {
            "purchase_price": "Prix d'achat unitaire (FCFA)",  # <-- Ajout de (FCFA)
        }
        widgets = {
            "threshold_alert": forms.NumberInput(attrs={"step": "0.01", "min": 0}),
            "purchase_price": forms.NumberInput(attrs={"step": "0.01", "min": 0}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }
        help_texts = {
            "purchase_price": "Optionnel — prix d'achat par unité.",
        }

class StockMovementForm(BootstrapFormMixin, forms.Form):
    """Formulaire d'entrée/sortie/ajustement."""

    movement_type = forms.ChoiceField(
        label="Type de mouvement",
        choices=[
            (StockMovement.Type.IN, "Entrée (Ajout)"),
            (StockMovement.Type.OUT, "Sortie (Retrait)"),
            (StockMovement.Type.ADJUSTMENT, "Ajustement (+/-)"),
        ],
        initial=StockMovement.Type.IN,
    )
    quantity = forms.DecimalField(
        label="Quantité",
        min_value=0.01,
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={"step": "0.01", "placeholder": "Ex. 10.5"}),
    )
    reason = forms.CharField(
        label="Motif (optionnel)",
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={"placeholder": "Ex. Achat fournisseur, perte, ajustement inventaire…"}),
    )