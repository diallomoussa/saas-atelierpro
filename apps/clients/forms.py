"""Formulaires de l'app clients."""

from __future__ import annotations

from django import forms
from apps.core.forms import BootstrapFormMixin
from apps.clients.models import Client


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
        )
        widgets = {
            "notes": forms.Textarea(attrs={"rows": 3}),
            "adresse": forms.Textarea(attrs={"rows": 2}),
        }


class ClientFilterForm(forms.Form):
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
        choices=[],  # rempli dynamiquement dans la vue
        widget=forms.Select(),
    )