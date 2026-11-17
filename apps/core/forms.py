"""Helpers et mixins pour les formulaires Django."""

from __future__ import annotations

from django import forms


class BootstrapFormMixin:
    """Applique automatiquement form-control / form-select aux widgets."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            widget = field.widget
            # Checkbox et Radio ont des styles Bootstrap distincts (form-check).
            if isinstance(widget, (forms.CheckboxInput, forms.RadioSelect)):
                continue
            
            current = widget.attrs.get("class", "")
            
            # Les Select utilisent form-select, tout le reste (dont FileInput) form-control
            if isinstance(widget, forms.Select):
                css = "form-select"
            else:
                css = "form-control"

            widget.attrs["class"] = f"{current} {css}".strip()

            # Champ obligatoire → indicateur visuel CSS
            if field.required:
                widget.attrs.setdefault("aria-required", "true")