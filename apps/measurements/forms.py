"""Formulaires de l'app measurements."""

from __future__ import annotations

from django import forms

from apps.measurements.models import GarmentType, Measurement


class MeasurementForm(forms.ModelForm):
    """Saisie d'une fiche de mesures.

    Les champs de mesure sont générés dynamiquement à partir du
    `fields_schema` du type de vêtement sélectionné. Ils sont nommés
    `measure_<key>` et recombinés dans `instance.values` à la sauvegarde.
    """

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
                self.fields[f"measure_{key}"] = forms.CharField(
                    label=label,
                    required=False,
                    initial=initial,
                )

    def _resolve_garment_type(self) -> GarmentType | None:
        if self.instance and self.instance.garment_type_id:
            return self.instance.garment_type
        gt_id = (self.data.get("garment_type") if self.data else None) or self.initial.get(
            "garment_type"
        )
        if gt_id:
            try:
                return GarmentType.objects.get(pk=gt_id)
            except (GarmentType.DoesNotExist, ValueError, TypeError):
                return None
        return None

    def save(self, commit: bool = True) -> Measurement:
        instance = super().save(commit=False)
        # Recompose `values` à partir des champs dynamiques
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

# ---------------------------------------------------------------------
# GarmentType — édition (avec éditeur de champs)
# ---------------------------------------------------------------------
class GarmentTypeForm(forms.ModelForm):
    """Métadonnées d'un type de vêtement (hors champs)."""

    class Meta:
        model = GarmentType
        fields = ("name", "order")
        widgets = {"order": forms.NumberInput(attrs={"min": 0})}


class FieldRowForm(forms.Form):
    """Une ligne de champ de mesure (key, label, unit)."""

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