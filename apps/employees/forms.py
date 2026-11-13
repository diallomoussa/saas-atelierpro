"""Formulaires de l'app employees."""

from __future__ import annotations

from django import forms

from apps.employees.models import Employee


class EmployeeForm(forms.ModelForm):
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
        widgets = {
            "hire_date": forms.DateInput(attrs={"type": "date"}),
            "monthly_salary": forms.NumberInput(attrs={"min": 0, "step": "0.01"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }