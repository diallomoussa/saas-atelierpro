"""Formulaires de l'app payments."""

from __future__ import annotations

from django import forms

from apps.core.forms import BootstrapFormMixin
from apps.payments.models import Expense, Payment


class PaymentForm(BootstrapFormMixin, forms.ModelForm):
    """Enregistrement d'un paiement sur une commande."""

    class Meta:
        model = Payment
        fields = ("amount", "method", "reference")
        widgets = {
            "amount": forms.NumberInput(attrs={"step": "0.01", "placeholder": "Ex. 5000"}),
            "reference": forms.TextInput(attrs={"placeholder": "Ex. N° de transaction Mobile Money"}),
        }

    def __init__(self, *args, order=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.order = order
        if order is not None:
            self.fields["amount"].help_text = (
                f"Solde restant : {order.balance_due:,.0f} FCFA".replace(",", " ")
            )

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if self.order is not None:
            if amount <= 0:
                raise forms.ValidationError("Le montant doit être strictement positif.")
            if amount + self.order.advance_amount > self.order.total_amount:
                raise forms.ValidationError(
                    f"Le paiement dépasse le solde ({self.order.balance_due:,.0f} FCFA).".replace(",", " ")
                )
        return amount


class ExpenseForm(BootstrapFormMixin, forms.ModelForm):
    """Création/édition d'une dépense."""

    class Meta:
        model = Expense
        fields = ("category", "amount", "description", "receipt_file")
        widgets = {
            "amount": forms.NumberInput(attrs={"step": "0.01", "placeholder": "Ex. 3000"}),
            "description": forms.TextInput(attrs={"placeholder": "Ex. Achat de 5 mètres de bazin"}),
        }