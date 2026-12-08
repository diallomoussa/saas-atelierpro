"""Formulaires de l'app employees."""

from __future__ import annotations

from django import forms
from apps.core.phone import normalize_phone_digits, validate_phone_number
from apps.core.forms import BootstrapFormMixin
from apps.core.widgets import PhotoInput
from apps.employees.models import (
    Employee,
    EmployeeGarmentRate,
    EmployeePayment,
    PayrollPeriod,
)
from apps.measurements.models import GarmentType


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

    def clean_phone(self):
        value = self.cleaned_data.get("phone", "")
        if not value:
            return ""
        normalized = validate_phone_number(value)
        return normalize_phone_digits(normalized)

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


class EmployeeGarmentRateForm(BootstrapFormMixin, forms.ModelForm):
    """Formulaire d'ajout d'un tarif par type de vêtement."""

    class Meta:
        model = EmployeeGarmentRate
        fields = ("garment_type", "rate")
        widgets = {
            "rate": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
        }

    def __init__(self, *args, employee=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.employee = employee

        # Label humain pour le "empty_label" du select
        self.fields["garment_type"].empty_label = "— Choisir un type —"
        self.fields["rate"].help_text = "Montant payé par vêtement de ce type."

        if employee is None:
            return

        # Limiter aux types de vêtement du tenant courant
        qs = GarmentType.objects.all()

        # Exclure ceux qui ont déjà un tarif spécifique actif (sauf en édition)
        existing = EmployeeGarmentRate.all_objects.filter(
            employee=employee, is_deleted=False
        ).values_list("garment_type_id", flat=True)
        if self.instance and self.instance.pk:
            existing = [g for g in existing if g != self.instance.garment_type_id]
        qs = qs.exclude(id__in=existing)

        self.fields["garment_type"].queryset = qs

class PayrollPeriodForm(BootstrapFormMixin, forms.ModelForm):
    """Création / édition d'une période de paie."""

    class Meta:
        model = PayrollPeriod
        fields = ("label", "start_date", "end_date")
        widgets = {
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }

    def clean(self):
        cleaned = super().clean()
        start = cleaned.get("start_date")
        end = cleaned.get("end_date")
        if start and end and start > end:
            self.add_error("end_date", "La date de fin doit être postérieure à la date de début.")
        return cleaned