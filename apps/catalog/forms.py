"""Formulaires du catalogue prêt-à-porter."""

from __future__ import annotations
from collections.abc import Collection

from django import forms
from django.core.exceptions import ValidationError
from django.forms.models import inlineformset_factory
from apps.catalog import models as catalog_models
from apps.catalog.models import ReadyToWearImage, ReadyToWearItem, ReadyToWearSale, ReadyToWearSaleLine, Subcategory
from apps.core.forms import BootstrapFormMixin


class ReadyToWearItemForm(BootstrapFormMixin, forms.ModelForm):
    """Création / édition d'un article prêt-à-porter."""

    class Meta:
        model = ReadyToWearItem
        fields = (
            # Identité
            "name",
            "category",
            "subcategory",
            "brand",
            "description",
            "tags",
            # Prix
            "price",
            "promotional_price",
            # Image principale
            "image",
            # Visibilité
            "is_active",
            "is_available",
            "is_featured",
            # SEO
            "meta_title",
            "meta_description",
            # Nouveauté
            "is_new_until",
            # Préparation P.9
            "has_sizes",
            "has_colors",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "meta_description": forms.Textarea(attrs={"rows": 2}),
            "is_new_until": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Filtre des sous-catégories par catégorie si possible
        category = None
        if self.is_bound:
            category = self.data.get("category")
        elif self.instance.pk:
            category = self.instance.category

        if category:
            self.fields["subcategory"].queryset = Subcategory.objects.filter(
                category=category
            ).order_by("order", "name")
        else:
            self.fields["subcategory"].queryset = Subcategory.objects.none()

    def clean_promotional_price(self):
        """Vérifie que le prix promo est bien inférieur au prix normal."""
        promo = self.cleaned_data.get("promotional_price")
        price = self.cleaned_data.get("price")
        if promo is not None and price is not None:
            if promo >= price:
                raise forms.ValidationError(
                    "Le prix promotionnel doit être inférieur au prix normal."
                )
            if promo < 0:
                raise forms.ValidationError(
                    "Le prix promotionnel ne peut pas être négatif."
                )
        return promo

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

class PublicCatalogFilterForm(forms.Form):
    """Filtres et tri pour la vitrine publique.

    Tous les champs sont optionnels. Les filtres sont combinables.
    Utilise GET (query string partageable).
    """

    q = forms.CharField(
        label="Recherche",
        required=False,
        widget=forms.TextInput(attrs={
            "placeholder": "Rechercher un produit…",
            "class": "form-control",
        }),
    )
    category = forms.ChoiceField(
        label="Catégorie",
        required=False,
        choices=[("", "Toutes")],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    subcategory = forms.ModelChoiceField(
        label="Sous-catégorie",
        required=False,
        queryset=Subcategory.objects.none(),
        empty_label="Toutes",
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    brand = forms.ChoiceField(
        label="Marque",
        required=False,
        choices=[("", "Toutes")],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    price_min = forms.DecimalField(
        label="Prix min (FCFA)",
        required=False,
        min_value=0,
        widget=forms.NumberInput(attrs={"placeholder": "0", "class": "form-control", "min": 0}),
    )
    price_max = forms.DecimalField(
        label="Prix max (FCFA)",
        required=False,
        min_value=0,
        widget=forms.NumberInput(attrs={"placeholder": "200000", "class": "form-control", "min": 0}),
    )
    availability = forms.ChoiceField(
        label="Disponibilité",
        required=False,
        choices=[
            ("", "Toutes"),
            ("in_stock", "En stock"),
            ("out_of_stock", "Épuisé"),
        ],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    promo = forms.ChoiceField(
        label="Promotion",
        required=False,
        choices=[
            ("", "Toutes"),
            ("yes", "En promo"),
            ("no", "Sans promo"),
        ],
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    sort = forms.ChoiceField(
        label="Tri",
        required=False,
        initial="new",
        choices=[
            ("new", "Nouveautés"),
            ("price_asc", "Prix croissant"),
            ("price_desc", "Prix décroissant"),
            ("popular", "Populaires"),
        ],
        widget=forms.Select(attrs={"class": "form-select", "onchange": "this.form.submit();"}),
    )

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant is None:
            return

        # Catégories disponibles dans le tenant (uniquement celles qui ont des produits)
        existing_categories = (
            ReadyToWearItem.all_objects.filter(
                tenant=tenant, is_active=True, is_deleted=False
            )
            .values_list("category", flat=True)
            .distinct()
        )
        cat_labels = dict(ReadyToWearItem.Category.choices)
        self.fields["category"].choices = [("", "Toutes")] + [
            (c, cat_labels.get(c, c)) for c in sorted(set(existing_categories))
        ]

        # Sous-catégories du tenant
        self.fields["subcategory"].queryset = (
            Subcategory.all_objects.filter(tenant=tenant)
            .order_by("category", "order", "name")
        )

        # Marques disponibles (non vides, distinctes)
        existing_brands = (
            ReadyToWearItem.all_objects.filter(
                tenant=tenant, is_active=True, is_deleted=False
            )
            .exclude(brand="")
            .values_list("brand", flat=True)
            .distinct()
            .order_by("brand")
        )
        self.fields["brand"].choices = [("", "Toutes")] + [
            (b, b) for b in sorted(set(existing_brands))
        ]

class CollectionForm(forms.ModelForm):
    """Création / édition d'une collection."""

    class Meta:
        model = catalog_models.Collection
        fields = (
            "name",
            "description",
            "cover_image",
            "auto_rule",
            "products",
            "order",
            "is_active",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 3}),
            "products": forms.SelectMultiple(attrs={"size": 10}),
            "order": forms.NumberInput(attrs={"min": 0}),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant is not None:
            self.fields["products"].queryset = ReadyToWearItem.objects.filter(
                is_active=True
            ).order_by("name")