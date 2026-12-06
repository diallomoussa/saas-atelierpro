"""Formulaires du catalogue prêt-à-porter."""

from __future__ import annotations

from django import forms
from django.core.exceptions import ValidationError
from django.forms.models import inlineformset_factory

from apps.catalog.models import ReadyToWearImage, ReadyToWearItem, ReadyToWearSale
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

class ReadyToWearSaleForm(forms.Form):
    """Formulaire de vente prêt-à-porter.

    L'article est pré-sélectionné via l'URL. Ce formulaire gère
    la quantité, le prix (modifiable), le client (optionnel), le mode
    de paiement et les notes.
    """

    quantity = forms.IntegerField(
        label="Quantité",
        min_value=1,
        initial=1,
        widget=forms.NumberInput(attrs={"min": 1}),
    )
    unit_price = forms.DecimalField(
        label="Prix unitaire (FCFA)",
        max_digits=12,
        decimal_places=2,
        min_value=0,
        widget=forms.NumberInput(attrs={"min": 0, "step": "1"}),
    )
    client = forms.ModelChoiceField(
        label="Client",
        queryset=None,  # rempli dans __init__
        required=False,
        empty_label="— Vente comptoir (aucun client) —",
    )
    payment_method = forms.ChoiceField(
        label="Mode de paiement",
        choices=ReadyToWearSale.PaymentMethod.choices,
        initial=ReadyToWearSale.PaymentMethod.CASH,
    )
    notes = forms.CharField(
        label="Notes",
        required=False,
        widget=forms.Textarea(attrs={"rows": 2}),
    )

    def __init__(self, *args, tenant=None, item=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant is not None:
            from apps.clients.models import Client

            self.fields["client"].queryset = Client.objects.all().order_by(
                "nom", "prenom"
            )
        if item is not None and not self.is_bound:
            self.fields["unit_price"].initial = item.price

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