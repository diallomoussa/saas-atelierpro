"""Formulaires du back-office SaaS."""

from __future__ import annotations

from django import forms

from apps.tenants.models import Plan


class PlanForm(forms.ModelForm):
    """Création / édition d'une formule tarifaire."""

    class Meta:
        model = Plan
        fields = (
            "name",
            "description",
            "price_monthly",
            "price_yearly",
            "max_users",
            "max_orders_per_month",
            "max_clients",
            "is_active",
            "sort_order",
        )
        widgets = {
            "description": forms.Textarea(attrs={"rows": 2}),
            "price_monthly": forms.NumberInput(attrs={"min": 0, "step": "100"}),
            "price_yearly": forms.NumberInput(attrs={"min": 0, "step": "1000"}),
            "sort_order": forms.NumberInput(attrs={"min": 0}),
        }
        help_texts = {
            "max_users": "Vide = illimité.",
            "max_orders_per_month": "Vide = illimité.",
            "max_clients": "Vide = illimité.",
        }