"""Formulaires de l'app employees."""

from __future__ import annotations

from django import forms

from apps.core.forms import BootstrapFormMixin
from apps.employees.models import Employee


class EmployeeForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Employee
        fields = (
            "first_name",
            "last_name",
            "function",
            "phone",
            "hire_date",
            "monthly_salary",
            "is_active",
            "notes",
        )
        labels = {
            "monthly_salary": "Salaire mensuel (FCFA)",
        }
        widgets = {
            "hire_date": forms.DateInput(attrs={"type": "date"}),
            "monthly_salary": forms.NumberInput(attrs={"min": 0, "step": "0.01", "placeholder": "Ex. 150000"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }