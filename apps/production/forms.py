"""Formulaires de l'app production."""

from __future__ import annotations

from django import forms

from apps.core.forms import BootstrapFormMixin
from apps.production.models import ProductionStage


class ProductionStageForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = ProductionStage
        fields = ("name", "order", "is_active")
        widgets = {
            "order": forms.NumberInput(attrs={"min": 0}),
        }