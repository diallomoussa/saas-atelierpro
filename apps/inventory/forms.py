"""Formulaires de l'app inventory."""

from __future__ import annotations

from django import forms

from apps.inventory.models import StockItem, StockMovement, Supplier


class SupplierForm(forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ("name", "phone", "email", "address", "notes")
        widgets = {"address": forms.Textarea(attrs={"rows": 2}), "notes": forms.Textarea(attrs={"rows": 2})}


class StockItemForm(forms.ModelForm):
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
        widgets = {
            "threshold_alert": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "purchase_price": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }
        help_texts = {
            "purchase_price": "Optionnel — prix d'achat par unité.",
        }


class StockMovementForm(forms.Form):
    """Formulaire d'entrée/sortie/ajustement."""

    movement_type = forms.ChoiceField(
        label="Type",
        choices=[
            (StockMovement.Type.IN, "Entrée"),
            (StockMovement.Type.OUT, "Sortie"),
            (StockMovement.Type.ADJUSTMENT, "Ajustement (+/-)"),
        ],
        initial=StockMovement.Type.IN,
    )
    quantity = forms.DecimalField(
        label="Quantité",
        min_value=0.01,
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(attrs={"min": 0.01, "step": "0.01"}),
    )
    reason = forms.CharField(
        label="Motif",
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={"placeholder": "Ex. Achat fournisseur, perte, ajustement inventaire…"}),
    )