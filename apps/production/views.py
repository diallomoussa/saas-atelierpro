"""Vues de l'app production."""

from __future__ import annotations

from django.contrib import messages
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import ListView, View
from django.views.generic.edit import CreateView, UpdateView

from apps.core.mixins import TenantFormMixin, TenantRequiredMixin, TenantSoftDeleteView
from apps.orders.models import Order
from apps.production.forms import ProductionStageForm
from apps.production.models import ProductionProgress, ProductionStage
from apps.production.services import (
    advance_and_sync_order,
    ensure_default_stages,
    ensure_progress_for_order,
    order_progress_summary,
)


# =====================================================================
# Vue générale : commandes en production
# =====================================================================
class ProductionOrdersListView(TenantRequiredMixin, ListView):
    """Liste des commandes avec leur avancement de production."""

    template_name = "production/list.html"
    context_object_name = "orders"
    paginate_by = 20

    def dispatch(self, request, *args, **kwargs):
        if request.tenant is not None:
            ensure_default_stages(request.tenant)
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        # Toutes les commandes non annulées, hors draft (pas encore en prod)
        qs = (
            Order.objects.exclude(status__in=[Order.Status.CANCELLED, Order.Status.DRAFT])
            .select_related("client")
            .prefetch_related(
                Prefetch(
                    "production_progress",
                    queryset=ProductionProgress.all_objects.filter(is_deleted=False).select_related("stage", "assigned_to"),
                )
            )
            .order_by("-order_date")
        )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        for order in ctx["orders"]:
            ensure_progress_for_order(order)
            order.progress_summary = order_progress_summary(order)
        ctx["page_title"] = "Production"
        return ctx


# =====================================================================
# Détail d'une commande (progressions)
# =====================================================================
class OrderProductionView(TenantRequiredMixin, View):
    """Vue détaillée de la production d'une commande."""

    def get(self, request, *args, **kwargs):
        order = get_object_or_404(Order.objects.all(), pk=kwargs["pk"])
        ensure_default_stages(request.tenant)
        ensure_progress_for_order(order)
        # Redirige vers la fiche commande (qui contient la section production)
        return redirect("orders:detail", pk=order.pk)


# =====================================================================
# Actions sur les étapes (POST)
# =====================================================================
class ProgressActionView(TenantRequiredMixin, View):
    """Endpoint POST : start ou complete une progression."""

    def post(self, request, *args, **kwargs):
        progress = get_object_or_404(
            ProductionProgress.objects.select_related("order", "stage"),
            pk=kwargs["pk"],
        )
        action = kwargs.get("action")
        if action == "start":
            progress.start()
            messages.success(request, f"Étape « {progress.stage.name} » démarrée.")
        elif action == "complete":
            progress.complete()
            messages.success(request, f"Étape « {progress.stage.name} » terminée.")
        advance_and_sync_order(progress.order)
        return redirect("orders:detail", pk=progress.order.pk)


# =====================================================================
# Configuration des étapes (CRUD)
# =====================================================================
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

class AssignEmployeeView(TenantRequiredMixin, View):
    """POST : assigne un employé à une progression."""

    def post(self, request, *args, **kwargs):
        progress = get_object_or_404(
            ProductionProgress.objects.select_related("order", "stage"),
            pk=kwargs["pk"],
        )
        employee_id = request.POST.get("employee_id") or None
        if employee_id:
            from apps.employees.models import Employee

            employee = get_object_or_404(Employee.objects.all(), pk=employee_id)
            progress.assigned_employee = employee
        else:
            progress.assigned_employee = None
        progress.save(update_fields=["assigned_employee", "updated_at"])
        messages.success(request, "Assignation mise à jour.")
        return redirect("orders:detail", pk=progress.order.pk)