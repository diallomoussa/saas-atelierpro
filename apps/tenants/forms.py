"""Formulaires de l'app tenants (paramètres d'atelier)."""

from __future__ import annotations

from django import forms

from apps.core.forms import BootstrapFormMixin
from apps.core.validators import validate_logo_size
from apps.tenants.models import Tenant, TenantSettings


TIMEZONE_CHOICES = [
    ("Africa/Bamako", "Mali (GMT)"),
    ("Africa/Dakar", "Sénégal (GMT)"),
    ("Africa/Abidjan", "Côte d'Ivoire (GMT)"),
    ("Africa/Ouagadougou", "Burkina Faso (GMT)"),
    ("Africa/Conakry", "Guinée (GMT)"),
    ("Africa/Lome", "Togo (GMT)"),
    ("Africa/Cotonou", "Bénin (GMT)"),
    ("Africa/Niamey", "Niger (GMT)"),
]


class TenantNameForm(BootstrapFormMixin, forms.ModelForm):
    """Édition du nom de l'atelier (slug et statut en lecture seule)."""

    class Meta:
        model = Tenant
        fields = ("name",)
        labels = {"name": "Nom de l'atelier"}
        widgets = {"name": forms.TextInput(attrs={"maxlength": 150})}


class TenantSettingsForm(BootstrapFormMixin, forms.ModelForm):
    """Édition des paramètres généraux."""

    timezone = forms.ChoiceField(label="Fuseau horaire", choices=TIMEZONE_CHOICES)

    class Meta:
        model = TenantSettings
        fields = (
            "logo",
            "phone",
            "email",
            "address",
            "currency",
            "timezone",
            "default_reference_prefix",
            "receipt_prefix",
            "payment_terms",
        )
        labels = {
            "default_reference_prefix": "Préfixe de référence (commandes)",
            "receipt_prefix": "Préfixe de référence (reçus)",
            "payment_terms": "Conditions de paiement",
        }
        widgets = {
            "address": forms.Textarea(attrs={"rows": 2}),
            "payment_terms": forms.Textarea(attrs={"rows": 3}),
            "phone": forms.TextInput(attrs={"placeholder": "+223 70 00 00 00"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["logo"].validators.append(validate_logo_size)
        if self.instance and self.instance.timezone:
            choices = list(self.fields["timezone"].choices)
            if not any(c[0] == self.instance.timezone for c in choices):
                choices.append((self.instance.timezone, self.instance.timezone))
                self.fields["timezone"].choices = choices

    def clean_phone(self):
        from apps.core.phone import normalize_phone_digits, validate_phone_number
        value = self.cleaned_data.get("phone", "")
        if not value:
            return ""
        normalized = validate_phone_number(value)
        return normalize_phone_digits(normalized)