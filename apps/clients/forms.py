"""Formulaires de l'app clients."""

from __future__ import annotations

from django import forms

from apps.clients.models import Client
from apps.core.forms import BootstrapFormMixin
from apps.core.widgets import PhotoInput


class ClientForm(BootstrapFormMixin, forms.ModelForm):
    """Création et édition d'un client."""

    class Meta:
        model = Client
        fields = (
            "nom",
            "prenom",
            "genre",
            "telephone",
            "whatsapp",
            "email",
            "ville",
            "adresse",
            "photo",
            "notes",
        )
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3}),
            "adresse": forms.Textarea(attrs={"rows": 2}),
            "photo": PhotoInput(),
        }


class ClientFilterForm(BootstrapFormMixin, forms.Form):
    """Filtres de la liste des clients."""

    q = forms.CharField(
        label="Recherche",
        required=False,
        widget=forms.TextInput(
            attrs={"placeholder": "Nom, prénom ou téléphone…", "autocomplete": "off"}
        ),
    )
    ville = forms.ChoiceField(
        label="Ville",
        required=False,
        choices=[],
        widget=forms.Select(),
    )