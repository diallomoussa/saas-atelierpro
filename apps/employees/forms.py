"""Formulaires de l'app employees."""

from __future__ import annotations

from django import forms

from apps.core.forms import BootstrapFormMixin
from apps.employees.models import Employee, EmployeePayment


class EmployeeForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = Employee
        fields = (
            "first_name",
            "last_name",
            "photo",
            "address",
            "function",
            "phone",
            "hire_date",
            "salary_type",
            "monthly_salary",
            "price_per_complet",
            "is_active",
            "notes",
        )
        labels = {
            "salary_type": "Mode de rémunération",
            "monthly_salary": "Salaire mensuel (FCFA)",
            "price_per_complet": "Prix par complet (FCFA)",
            "address": "Adresse",
        }
        widgets = {
            "hire_date": forms.DateInput(attrs={"type": "date"}),
            "monthly_salary": forms.NumberInput(attrs={"min": 0, "step": "0.01", "placeholder": "Ex. 150000"}),
            "price_per_complet": forms.NumberInput(attrs={"min": 0, "step": "0.01", "placeholder": "Ex. 2500"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
            "address": forms.Textarea(attrs={"rows": 2}),
        }

    def clean(self):
        cleaned_data = super().clean()
        salary_type = cleaned_data.get("salary_type")
        monthly = cleaned_data.get("monthly_salary")
        per_complete = cleaned_data.get("price_per_complet")

        if salary_type == Employee.SalaryType.MONTHLY and not monthly:
            self.add_error("monthly_salary", "Veuillez renseigner le salaire mensuel.")
        
        if salary_type == Employee.SalaryType.PER_COMPLETE and not per_complete:
            self.add_error("price_per_complet", "Veuillez renseigner le prix par complet.")

        return cleaned_data

class EmployeePaymentForm(BootstrapFormMixin, forms.ModelForm):
    class Meta:
        model = EmployeePayment
        fields = ("amount", "payment_type", "payment_date", "reference_period", "notes")
        labels = {"amount": "Montant (FCFA)"}
        widgets = {
            "payment_date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
            "reference_period": forms.TextInput(attrs={"placeholder": "Ex. Novembre 2026"}),
        }

    def __init__(self, *args, employee=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.employee = employee
        if employee:
            if employee.salary_type == Employee.SalaryType.MONTHLY and employee.monthly_salary:
                self.fields["amount"].initial = employee.monthly_salary
                self.fields["amount"].help_text = f"Salaire mensuel configuré : {employee.monthly_salary} FCFA"
                self.fields["payment_type"].initial = EmployeePayment.PaymentType.SALARY
            elif employee.salary_type == Employee.SalaryType.PER_COMPLETE:
                self.fields["payment_type"].initial = EmployeePayment.PaymentType.COMPLET
                if employee.price_per_complet:
                    self.fields["amount"].help_text = f"Prix par complet : {employee.price_per_complet} FCFA"