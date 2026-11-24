"""Formulaires de l'app clients."""

from __future__ import annotations

from django import forms

from apps.clients.models import Client
from apps.core.forms import BootstrapFormMixin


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
            "notes",
            "photo",
        )
        labels = {
            "photo": "Photo du client",
        }
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3}),
            "adresse": forms.Textarea(attrs={"rows": 2}),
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