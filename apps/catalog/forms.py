"""Formulaires du catalogue prêt-à-porter."""

from __future__ import annotations

from django import forms
from django.core.exceptions import ValidationError
from django.forms.models import inlineformset_factory

from apps.catalog.models import ReadyToWearImage, ReadyToWearItem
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