"""Formulaires du back-office SaaS."""

from __future__ import annotations

from django import forms
from apps.core.forms import BootstrapFormMixin
from apps.tenants.models import Plan


class PlanForm(BootstrapFormMixin, forms.ModelForm):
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
        labels = {
            "price_monthly": "Prix mensuel (FCFA)",
            "price_yearly": "Prix annuel (FCFA)",
            "max_users": "Limite d'utilisateurs",
            "max_orders_per_month": "Limite de commandes / mois",
            "max_clients": "Limite de clients",
        }
        widgets = {
            "description": forms.Textarea(attrs={"rows": 2}),
            "price_monthly": forms.NumberInput(attrs={"min": 0, "step": "500"}),
            "price_yearly": forms.NumberInput(attrs={"min": 0, "step": "5000"}),
            "sort_order": forms.NumberInput(attrs={"min": 0}),
        }
        help_texts = {
            "max_users": "Vide = illimité.",
            "max_orders_per_month": "Vide = illimité.",
            "max_clients": "Vide = illimité.",
        }