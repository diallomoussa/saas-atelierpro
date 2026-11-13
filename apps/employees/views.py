"""Vues de l'app employees."""

from __future__ import annotations

from django.contrib import messages
from django.db.models import Q
from django.urls import reverse_lazy
from django.views.generic import DetailView, ListView
from django.views.generic.edit import CreateView, UpdateView

from apps.core.mixins import TenantFormMixin, TenantRequiredMixin, TenantSoftDeleteView
from apps.employees.forms import EmployeeForm
from apps.employees.models import Employee


class EmployeeListView(TenantRequiredMixin, ListView):
    model = Employee
    template_name = "employees/list.html"
    context_object_name = "employees"
    paginate_by = 20

    def get_queryset(self):
        qs = Employee.objects.all()
        q = self.request.GET.get("q", "").strip()
        active = self.request.GET.get("active")
        if q:
            qs = qs.filter(
                Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
                | Q(phone__icontains=q)
            )
        if active == "1":
            qs = qs.filter(is_active=True)
        elif active == "0":
            qs = qs.filter(is_active=False)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Employés"
        ctx["q"] = self.request.GET.get("q", "")
        ctx["active"] = self.request.GET.get("active", "")
        return ctx


class EmployeeDetailView(TenantRequiredMixin, DetailView):
    model = Employee
    template_name = "employees/detail.html"
    context_object_name = "employee"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = self.object.get_full_name()
        ctx["assignments"] = (
            self.object.production_tasks.select_related("order", "stage")
            .filter(is_deleted=False)
            .order_by("-created_at")[:20]
        )
        return ctx


class EmployeeCreateView(TenantFormMixin, CreateView):
    model = Employee
    form_class = EmployeeForm
    template_name = "employees/form.html"
    success_url = reverse_lazy("employees:list")

    def form_valid(self, form):
        messages.success(self.request, "Employé créé.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouvel employé"
        ctx["submit_label"] = "Créer"
        return ctx


class EmployeeUpdateView(TenantFormMixin, UpdateView):
    model = Employee
    form_class = EmployeeForm
    template_name = "employees/form.html"
    success_url = reverse_lazy("employees:list")

    def form_valid(self, form):
        messages.success(self.request, "Employé mis à jour.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Modifier {self.object.get_full_name()}"
        ctx["submit_label"] = "Enregistrer"
        return ctx


class EmployeeDeleteView(TenantSoftDeleteView):
    model = Employee
    template_name = "employees/confirm_delete.html"

    def get_success_url(self):
        messages.success(self.request, "Employé archivé.")
        return reverse_lazy("employees:list")