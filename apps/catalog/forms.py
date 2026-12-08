"""Formulaires du catalogue prêt-à-porter."""

from __future__ import annotations

from django import forms
from django.core.exceptions import ValidationError
from django.forms.models import inlineformset_factory

from apps.catalog.models import ReadyToWearImage, ReadyToWearItem, ReadyToWearSale, ReadyToWearSaleLine
from apps.core.forms import BootstrapFormMixin


class ReadyToWearItemForm(BootstrapFormMixin, forms.ModelForm):
    """Création / édition d'un article prêt-à-porter."""

    class Meta:
        model = ReadyToWearItem
        fields = (
            "name",
            "category",
            "price",
            "image",
            "description",
            "tags",
            "is_active",
            "is_available",
            "is_featured",
        )
        labels = {
            "price": "Prix (FCFA)",
            "is_active": "Visible sur la vitrine",
            "is_available": "Disponible (en stock)",
            "is_featured": "Mettre à la une",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 4}),
            "tags": forms.TextInput(attrs={"placeholder": "wax, brodé, cérémonie"}),
            "price": forms.NumberInput(attrs={"min": 0, "step": "100"}),
        }
        help_texts = {
            "price": "Prix de vente en FCFA.",
            "tags": "Séparez les mots-clés par des virgules.",
            "is_active": "Décochez pour masquer complètement l'article de la vitrine.",
            "is_available": "Décochez si l'article est épuisé (il restera visible mais grisé).",
            "is_featured": "Les articles à la une apparaissent en premier sur la vitrine.",
        }

    def clean_image(self):
        image = self.cleaned_data.get("image")
        if image and image.size > 5 * 1024 * 1024:
            raise ValidationError("L'image ne doit pas dépasser 5 Mo.")
        return image

class ReadyToWearImageForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ReadyToWearImage
        fields = ("image", "is_primary", "order")
        labels = {"is_primary": "Image principale", "order": "Ordre"}
        widgets = {"order": forms.NumberInput(attrs={"min": 0})}


ReadyToWearImageFormSet = inlineformset_factory(
    ReadyToWearItem,
    ReadyToWearImage,
    form=ReadyToWearImageForm,
    extra=2,
    can_delete=True,
    min_num=0,
    max_num=8,
    validate_max=True,
)

from django.forms import inlineformset_factory


class ReadyToWearSaleLineForm(forms.ModelForm):
    """Formulaire d'une ligne de vente."""

    class Meta:
        model = ReadyToWearSaleLine
        fields = ("item", "quantity", "unit_price")
        widgets = {
            "item": forms.Select(attrs={"class": "form-select"}),
            "quantity": forms.NumberInput(attrs={"min": 1, "class": "form-control"}),
            "unit_price": forms.NumberInput(attrs={"min": 0, "step": "1", "class": "form-control"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["item"].queryset = ReadyToWearItem.objects.all()


SaleLineFormSet = inlineformset_factory(
    ReadyToWearSale,
    ReadyToWearSaleLine,
    form=ReadyToWearSaleLineForm,
    extra=1,
    can_delete=True,
    min_num=1,
    validate_min=True,
)


class ReadyToWearSaleForm(forms.ModelForm):
    """Formulaire de l'en-tête de vente (client, paiement, notes)."""

    class Meta:
        model = ReadyToWearSale
        fields = ("client", "payment_method", "notes")
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant is not None:
            from apps.clients.models import Client
            self.fields["client"].queryset = Client.objects.all().order_by("nom", "prenom")

class StockAdjustForm(forms.Form):
    """Ajustement manuel du stock d'un article prêt-à-porter."""

    new_quantity = forms.IntegerField(
        label="Nouvelle quantité en stock",
        min_value=-999,
        max_value=99999,
        widget=forms.NumberInput(attrs={"min": -999, "max": 99999}),
    )
    reason = forms.CharField(
        label="Raison de l'ajustement",
        required=False,
        max_length=255,
        widget=forms.TextInput(
            attrs={
                "placeholder": "Ex. Réapprovisionnement, perte, inventaire physique…"
            }
        ),
    )