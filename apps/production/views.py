"""Vues de l'app production."""

from __future__ import annotations

from django.contrib import messages
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import ListView
from django.views.generic.edit import CreateView, UpdateView

from apps.core.mixins import TenantFormMixin, TenantRequiredMixin, TenantSoftDeleteView
from apps.employees.models import Employee
from apps.orders.models import Order
from apps.production.forms import ProductionStageForm
from apps.production.models import ProductionProgress, ProductionStage
from apps.production.services import (
    advance_and_sync_order,
    ensure_default_stages,
    ensure_progress_for_order,
    order_progress_summary,
)


class ProductionOrdersListView(TenantRequiredMixin, ListView):
    template_name = "production/list.html"
    context_object_name = "orders"
    paginate_by = 20

    def dispatch(self, request, *args, **kwargs):
        if request.tenant is not None:
            ensure_default_stages(request.tenant)
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return (
            Order.objects.exclude(status__in=[Order.Status.CANCELLED, Order.Status.DRAFT])
            .select_related("client")
            .prefetch_related(
                Prefetch(
                    "production_progress",
                    queryset=ProductionProgress.all_objects.filter(is_deleted=False).select_related("stage", "assigned_employee"),
                )
            )
            .order_by("-order_date")
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        for order in ctx["orders"]:
            ensure_progress_for_order(order)
            order.progress_summary = order_progress_summary(order)
        ctx["page_title"] = "Production"
        return ctx


class OrderProductionView(TenantRequiredMixin, View):
    def get(self, request, *args, **kwargs):
        order = get_object_or_404(Order.objects.all(), pk=kwargs["pk"])
        ensure_default_stages(request.tenant)
        ensure_progress_for_order(order)
        return redirect("orders:detail", pk=order.pk)


class ProgressActionView(TenantRequiredMixin, View):
    """POST : démarrer ou terminer une étape de production.

    Règle métier : une étape ne peut PAS être démarrée sans employé assigné.
    """

    def post(self, request, *args, **kwargs):
        progress = get_object_or_404(
            ProductionProgress.objects.select_related("order", "stage", "assigned_employee"),
            pk=kwargs["pk"],
        )
        action = kwargs.get("action")

        if action == "start":
            # ✅ Règle : impossible de démarrer sans employé assigné
            if progress.assigned_employee is None:
                messages.error(
                    request,
                    f"Impossible de démarrer « {progress.stage.name} » : "
                    "assignez d'abord un employé à cette étape.",
                )
                return redirect("orders:detail", pk=progress.order.pk)

            progress.start()
            messages.success(
                request,
                f"Étape « {progress.stage.name} » démarrée "
                f"(assignée à {progress.assigned_employee.get_full_name()}).",
            )

        elif action == "complete":
            progress.complete()
            messages.success(request, f"Étape « {progress.stage.name} » terminée.")

        advance_and_sync_order(progress.order)
        return redirect("orders:detail", pk=progress.order.pk)


class AssignEmployeeView(TenantRequiredMixin, View):
    """POST : assigne (ou désassigne) un employé à une progression.

    Robuste face aux filtres multi-tenant : on utilise `all_objects`
    avec vérification explicite du tenant du tenant courant.
    """

    def post(self, request, *args, **kwargs):
        # 1. Récupérer la progression (via le manager filtré par tenant)
        progress = get_object_or_404(
            ProductionProgress.objects.select_related("order", "stage"),
            pk=kwargs["pk"],
        )

        # 2. Récupérer l'employé (via all_objects + vérif manuelle du tenant)
        employee_id = request.POST.get("employee_id") or None
        employee = None
        if employee_id:
            try:
                employee = Employee.all_objects.get(pk=employee_id)
            except Employee.DoesNotExist:
                messages.error(request, "Employé introuvable.")
                return redirect("orders:detail", pk=progress.order.pk)

            # Sécurité multi-tenant : refuser un employé d'un autre atelier
            if employee.tenant_id != progress.tenant_id:
                messages.error(request, "Cet employé n'appartient pas à cet atelier.")
                return redirect("orders:detail", pk=progress.order.pk)

        # 3. Assigner (ou désassigner) + sauvegarder
        progress.assigned_employee = employee
        progress.save(update_fields=["assigned_employee", "updated_at"])

        if employee:
            messages.success(
                request,
                f"Étape « {progress.stage.name} » assignée à {employee.get_full_name()}.",
            )
        else:
            messages.success(request, f"Assignation retirée pour « {progress.stage.name} ».")

        return redirect("orders:detail", pk=progress.order.pk)


class StageListView(TenantRequiredMixin, ListView):
    model = ProductionStage
    template_name = "production/stage_list.html"
    context_object_name = "stages"

    def get_queryset(self):
        return ProductionStage.objects.all()

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Étapes de production"
        return ctx


class StageCreateView(TenantFormMixin, CreateView):
    model = ProductionStage
    form_class = ProductionStageForm
    template_name = "production/stage_form.html"
    success_url = reverse_lazy("production:stage_list")

    def form_valid(self, form):
        messages.success(self.request, "Étape créée.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouvelle étape"
        ctx["submit_label"] = "Créer"
        return ctx


class StageUpdateView(TenantFormMixin, UpdateView):
    model = ProductionStage
    form_class = ProductionStageForm
    template_name = "production/stage_form.html"
    success_url = reverse_lazy("production:stage_list")

    def form_valid(self, form):
        messages.success(self.request, "Étape mise à jour.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Modifier « {self.object.name} »"
        ctx["submit_label"] = "Enregistrer"
        return ctx


class StageDeleteView(TenantSoftDeleteView):
    model = ProductionStage
    template_name = "production/stage_confirm_delete.html"

    def get_success_url(self):
        messages.success(self.request, "Étape archivée.")
        return reverse_lazy("production:stage_list")