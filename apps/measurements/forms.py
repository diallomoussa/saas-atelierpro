"""Formulaires de l'app measurements."""

from __future__ import annotations

from django import forms

from apps.core.forms import BootstrapFormMixin
from apps.measurements.models import GarmentType, Measurement


# =====================================================================
# Formulaire de saisie des mesures (avec champs dynamiques)
# =====================================================================
class MeasurementForm(BootstrapFormMixin, forms.ModelForm):
    """Saisie d'une fiche de mesures."""

    class Meta:
        model = Measurement
        fields = ("garment_type", "notes")
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["garment_type"].queryset = GarmentType.objects.all()

        garment_type = self._resolve_garment_type()
        if garment_type is not None:
            for field in garment_type.fields_schema or []:
                key = field.get("key")
                label = field.get("label", key)
                unit = field.get("unit", "")
                if unit:
                    label = f"{label} ({unit})"
                initial = (self.instance.values or {}).get(key, "") if self.instance else ""
                
                # ⚠️ CORRECTION ICI : On applique explicitement la classe form-control
                # et on ajoute inputmode="decimal" pour le clavier mobile
                self.fields[f"measure_{key}"] = forms.CharField(
                    label=label,
                    required=False,
                    initial=initial,
                    widget=forms.TextInput(attrs={
                        "class": "form-control",
                        "inputmode": "decimal",
                        "placeholder": "0.0"
                    }),
                )

    def _resolve_garment_type(self) -> GarmentType | None:
        if self.instance and self.instance.garment_type_id:
            return self.instance.garment_type
        gt_id = (self.data.get("garment_type") if self.data else None) or self.initial.get("garment_type")
        if gt_id:
            try:
                return GarmentType.objects.get(pk=gt_id)
            except (GarmentType.DoesNotExist, ValueError, TypeError):
                return None
        return None

    def save(self, commit: bool = True) -> Measurement:
        instance = super().save(commit=False)
        gt = instance.garment_type
        values = {}
        for field in gt.fields_schema or []:
            key = field.get("key")
            val = self.cleaned_data.get(f"measure_{key}", "")
            if val not in (None, ""):
                values[key] = str(val).strip()
        instance.values = values
        if commit:
            instance.save()
        return instance


# =====================================================================
# Formulaire CRUD des types de vêtements (inchangé)
# =====================================================================
class GarmentTypeForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = GarmentType
        fields = ("name", "order")
        widgets = {"order": forms.NumberInput(attrs={"min": 0})}


class FieldRowForm(BootstrapFormMixin, forms.Form):
    key = forms.SlugField(max_length=40, label="Clé")
    label = forms.CharField(max_length=80, label="Libellé")
    unit = forms.CharField(max_length=20, label="Unité", required=False)


FieldRowFormSet = forms.formset_factory(
    FieldRowForm,
    extra=2,
    can_delete=True,
    min_num=1,
    validate_min=True,
)