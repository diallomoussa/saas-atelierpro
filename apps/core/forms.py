"""Utilitaires de formulaires partagés.

Fournit un mixin qui ajoute automatiquement les classes Bootstrap aux
widgets Django, sans avoir à les spécifier champ par champ.
"""

from __future__ import annotations

from django import forms
from django.forms.widgets import Input


class BootstrapFormMixin:
    """Ajoute les classes Bootstrap appropriées à chaque widget.

    Usage :
        class ClientForm(BootstrapFormMixin, forms.ModelForm):
            ...

    Règles :
      - Select / SelectMultiple → form-select
      - CheckboxInput           → form-check-input
      - Textarea                → form-control
      - FileInput               → skip (géré par PhotoInput custom)
      - Autres (Input)          → form-control
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            self._apply_bootstrap_class(field)

    @staticmethod
    def _apply_bootstrap_class(field: forms.Field) -> None:
        widget = field.widget

        # Skip les file inputs : gérés par des widgets custom (PhotoInput)
        if isinstance(widget, forms.FileInput):
            return

        if isinstance(widget, (forms.CheckboxInput, forms.CheckboxSelectMultiple)):
            bootstrap_class = "form-check-input"
        elif isinstance(widget, forms.Select):
            bootstrap_class = "form-select"
        elif isinstance(widget, forms.Textarea):
            bootstrap_class = "form-control"
        elif isinstance(widget, Input):
            # Input couvre : TextInput, EmailInput, PasswordInput, NumberInput,
            # DateInput, URLInput, TelInput, HiddenInput, etc.
            bootstrap_class = "form-control"
        else:
            # Fallback (widgets exotiques) : on applique form-control par défaut
            bootstrap_class = "form-control"

        existing = (widget.attrs.get("class") or "").split()
        if bootstrap_class not in existing:
            existing.append(bootstrap_class)
            widget.attrs["class"] = " ".join(existing).strip()