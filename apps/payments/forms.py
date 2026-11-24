"""Formulaires de l'app payments."""

from __future__ import annotations

from django import forms
from apps.payments.models import TreasuryAccount
from apps.core.forms import BootstrapFormMixin
from apps.payments.models import Expense, Payment, TreasuryAccount, TreasuryTransfer

class PaymentForm(BootstrapFormMixin, forms.ModelForm):
    """Enregistrement d'un paiement sur une commande."""

    class Meta:
        model = Payment
        fields = ("amount", "method", "reference", "treasury_account")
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

        if "treasury_account" in self.fields:
            self.fields["treasury_account"].queryset = TreasuryAccount.all_objects.filter(
                tenant=order.tenant, is_active=True, is_deleted=False
            ) if order else TreasuryAccount.all_objects.none()
            self.fields["treasury_account"].required = False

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
        fields = ("category", "amount", "description", "receipt_file", "treasury_account")
        widgets = {
            "amount": forms.NumberInput(attrs={"step": "0.01", "placeholder": "Ex. 3000"}),
            "description": forms.TextInput(attrs={"placeholder": "Ex. Achat de 5 mètres de bazin"}),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if "treasury_account" in self.fields:
            from apps.payments.models import TreasuryAccount
            self.fields["treasury_account"].queryset = (
                TreasuryAccount.all_objects.filter(
                    tenant=tenant, is_active=True, is_deleted=False
                ) if tenant else TreasuryAccount.all_objects.none()
            )

class TreasuryAccountForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = TreasuryAccount
        fields = ("name", "account_type", "initial_balance", "is_active", "notes")
        labels = {"initial_balance": "Solde initial (FCFA)"}
        widgets = {
            "initial_balance": forms.NumberInput(attrs={"step": "0.01", "min": 0}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

class TreasuryTransferForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = TreasuryTransfer
        fields = ("from_account", "to_account", "amount", "transfer_date", "notes")
        labels = {"amount": "Montant (FCFA)"}
        widgets = {
            "amount": forms.NumberInput(attrs={"step": "0.01", "min": 0}),
            "transfer_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, tenant=None, **kwargs):
        super().__init__(*args, **kwargs)
        if tenant:
            accounts = TreasuryAccount.all_objects.filter(
                tenant=tenant, is_active=True, is_deleted=False
            ).order_by("name")
            self.fields["from_account"].queryset = accounts
            self.fields["to_account"].queryset = accounts