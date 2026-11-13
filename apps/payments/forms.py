"""Formulaires de l'app payments."""

from __future__ import annotations

from django import forms

from apps.payments.models import Expense, Payment


class PaymentForm(forms.ModelForm):
    """Enregistrement d'un paiement sur une commande."""

    class Meta:
        model = Payment
        fields = ("amount", "method", "reference")
        widgets = {
            "amount": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "reference": forms.TextInput(attrs={"placeholder": "Ex. numéro transaction"}),
        }

    def __init__(self, *args, order=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.order = order
        if order is not None:
            self.fields["amount"].help_text = (
                f"Solde restant : {order.balance_due} FCFA"
            )

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if self.order is not None:
            if amount <= 0:
                raise forms.ValidationError("Le montant doit être strictement positif.")
            if amount + self.order.advance_amount > self.order.total_amount:
                raise forms.ValidationError(
                    f"Le paiement dépasse le solde ({self.order.balance_due} FCFA)."
                )
        return amount


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ("category", "amount", "description", "receipt_file")
        widgets = {
            "amount": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "description": forms.TextInput(attrs={"placeholder": "Ex. Achat 5 mètres de bazin"}),
        }