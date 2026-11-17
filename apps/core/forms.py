"""Helpers et mixins pour les formulaires Django."""

from __future__ import annotations

from django import forms


class BootstrapFormMixin:
    """Applique automatiquement form-control / form-select aux widgets.

    Utilisation :
        class ClientForm(BootstrapFormMixin, forms.ModelForm):
            ...

    Évite la répétition de `widgets = {'champ': forms.TextInput(attrs={'class': 'form-control'}), ...}`
    sur chaque formulaire du projet.
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            widget = field.widget
            # Checkbox, radio et file ont des styles Bootstrap distincts.
            if isinstance(
                widget,
                (forms.CheckboxInput, forms.RadioSelect, forms.FileInput),
            ):
                continue
            current = widget.attrs.get("class", "")
            css = "form-select" if isinstance(widget, forms.Select) else "form-control"
            widget.attrs["class"] = f"{current} {css}".strip()
            # Champ obligatoire → indicateur visuel CSS (via .form-label.required)
            if field.required:
                widget.attrs.setdefault("aria-required", "true")