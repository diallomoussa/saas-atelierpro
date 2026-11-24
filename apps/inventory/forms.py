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
            "max_quantity",
            "purchase_price",
            "supplier",
            "notes",
        )
        labels = {
            "purchase_price": "Prix d'achat unitaire (FCFA)",
            "max_quantity": "Stock maximum",
        }
        widgets = {
            "threshold_alert": forms.NumberInput(attrs={"step": "0.01", "min": 0}),
            "max_quantity": forms.NumberInput(attrs={"step": "0.01", "min": 0}),
            "purchase_price": forms.NumberInput(attrs={"step": "0.01", "min": 0}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }
        help_texts = {
            "purchase_price": "Optionnel — prix d'achat par unité.",
            "max_quantity": "Optionnel — alerte si quantité ≥ maximum.",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Fix : force le queryset à jour dans le contexte tenant actuel
        self.fields["supplier"].queryset = Supplier.objects.all().order_by("name")
        self.fields["supplier"].empty_label = "— Sélectionner un fournisseur —"


class StockMovementForm(BootstrapFormMixin, forms.Form):
    """Formulaire d'entrée/sortie/ajustement."""

    movement_type = forms.ChoiceField(
        label="Type de mouvement",
        choices=[
            (StockMovement.Type.IN, "Entrée (Achat)"),
            (StockMovement.Type.OUT, "Sortie (Vente / Consommation)"),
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
    unit_price = forms.DecimalField(
        label="Prix unitaire (FCFA)",
        required=False,
        max_digits=12,
        decimal_places=2,
        min_value=0,
        widget=forms.NumberInput(attrs={"step": "0.01", "placeholder": "Ex. 1000"}),
    )
    reason = forms.CharField(
        label="Motif",
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={"placeholder": "Ex. Achat fournisseur, vente, perte…"}),
    )

    def __init__(self, *args, stock_item=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.stock_item = stock_item
        if stock_item and stock_item.purchase_price:
            self.fields["unit_price"].initial = stock_item.purchase_price
            self.fields["unit_price"].help_text = (
                f"Par défaut : {stock_item.purchase_price} FCFA (prix d'achat de l'article)."
            )