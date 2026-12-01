"""Formulaires de l'app employees."""

from __future__ import annotations

from django import forms

from apps.core.forms import BootstrapFormMixin
from apps.core.widgets import PhotoInput
from apps.employees.models import Employee, EmployeePayment


class EmployeeForm(BootstrapFormMixin, forms.ModelForm):
    """Création et édition d'un employé."""

    class Meta:
        model = Employee
        fields = (
            "first_name",
            "last_name",
            "photo",
            "function",
            "phone",
            "address",
            "hire_date",
            "salary_type",
            "monthly_salary",
            "price_per_complet",
            "is_active",
            "notes",
        )
        widgets = {
            "hire_date": forms.DateInput(attrs={"type": "date"}),
            "monthly_salary": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "price_per_complet": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
            "address": forms.Textarea(attrs={"rows": 2}),
            "photo": PhotoInput(),
        }

    def clean(self):
        cleaned = super().clean()
        salary_type = cleaned.get("salary_type")
        monthly = cleaned.get("monthly_salary")
        per_complete = cleaned.get("price_per_complet")

        if salary_type == Employee.SalaryType.MONTHLY and not monthly:
            self.add_error(
                "monthly_salary",
                "Un salaire mensuel est requis pour le mode « Salaire mensuel ».",
            )
        if salary_type == Employee.SalaryType.PER_COMPLETE and not per_complete:
            self.add_error(
                "price_per_complet",
                "Un prix par complet est requis pour le mode « À la pièce ».",
            )
        return cleaned


class EmployeePaymentForm(BootstrapFormMixin, forms.ModelForm):
    """Enregistrement d'un paiement à un employé."""

    class Meta:
        model = EmployeePayment
        fields = (
            "amount",
            "payment_type",
            "payment_date",
            "reference_period",
            "notes",
        )
        widgets = {
            "amount": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "payment_date": forms.DateInput(attrs={"type": "date"}),
            "reference_period": forms.TextInput(
                attrs={"placeholder": "Ex. Novembre 2026"}
            ),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def clean_amount(self):
        amount = self.cleaned_data["amount"]
        if amount <= 0:
            raise forms.ValidationError("Le montant doit être strictement positif.")
        return amount