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

from apps.tenants.models import SubscriptionPayment


class SubscriptionActivationForm(BootstrapFormMixin, forms.Form):
    """Formulaire d'activation / renouvellement d'un abonnement."""

    plan = forms.ModelChoiceField(
        label="Formule",
        queryset=Plan.objects.filter(is_active=True).order_by("sort_order", "price_monthly"),
        empty_label=None,
    )
    period = forms.ChoiceField(
        label="Durée",
        choices=SubscriptionPayment.Period.choices,
        initial=SubscriptionPayment.Period.YEARLY,
    )
    method = forms.ChoiceField(
        label="Mode de paiement",
        choices=SubscriptionPayment.Method.choices,
        initial=SubscriptionPayment.Method.MOBILE_MONEY,
    )
    reference = forms.CharField(
        label="Référence",
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={"placeholder": "Ex. N° de transaction Mobile Money"}),
    )
    notes = forms.CharField(
        label="Notes",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3, "placeholder": "Ex. Renouvellement annuel 2026"}),
    )

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.tenant = tenant
        if tenant and tenant.current_subscription:
            self.fields["plan"].initial = tenant.current_subscription.plan