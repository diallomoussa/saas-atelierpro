"""Vues de l'app inventory."""

from __future__ import annotations

from django.contrib import messages
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import DetailView, ListView, View
from django.views.generic.edit import CreateView, UpdateView
from apps.payments.models import Expense
from apps.core.mixins import TenantFormMixin, TenantRequiredMixin, TenantSoftDeleteView
from apps.inventory.forms import StockItemForm, StockMovementForm, SupplierForm
from apps.inventory.models import StockItem, Supplier
from apps.inventory.services import low_stock_items, record_movement
from django.shortcuts import render, get_object_or_404, redirect

# =====================================================================
# Articles
# =====================================================================
class StockItemListView(TenantRequiredMixin, ListView):
    model = StockItem
    template_name = "inventory/item_list.html"
    context_object_name = "items"
    paginate_by = 20

    def get_queryset(self):
        qs = StockItem.objects.select_related("supplier").all()
        q = self.request.GET.get("q", "").strip()
        cat = self.request.GET.get("category")
        low = self.request.GET.get("low")
        if q:
            qs = qs.filter(name__icontains=q)
        if cat:
            qs = qs.filter(category=cat)
        if low == "1":
            qs = qs.filter(quantity__lte=models_F())
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Stocks"
        ctx["q"] = self.request.GET.get("q", "")
        ctx["category"] = self.request.GET.get("category", "")
        ctx["low_filter"] = self.request.GET.get("low", "")
        ctx["categories"] = StockItem.Category.choices
        ctx["low_count"] = len(low_stock_items(self.request.tenant))
        return ctx


def models_F():
    from django.db.models import F
    return F("threshold_alert")


class StockItemDetailView(TenantRequiredMixin, DetailView):
    model = StockItem
    template_name = "inventory/item_detail.html"
    context_object_name = "item"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["movements"] = (
            self.object.movements.select_related("created_by")
            .filter(is_deleted=False)
            .order_by("-created_at")[:30]
        )
        ctx["movement_form"] = StockMovementForm()
        ctx["page_title"] = self.object.name
        return ctx


class StockItemCreateView(TenantFormMixin, CreateView):
    model = StockItem
    form_class = StockItemForm
    template_name = "inventory/item_form.html"
    success_url = reverse_lazy("inventory:item_list")

    def form_valid(self, form):
        messages.success(self.request, "Article créé.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouvel article"
        ctx["submit_label"] = "Créer"
        return ctx

    def render_to_response(self, context, **response_kwargs):
        # Force le rendu dans le contexte tenant actuel
        # (sinon les querysets filtrés par tenant sont vides au rendu différé)
        response = super().render_to_response(context, **response_kwargs)
        response.render()
        return response


class StockItemUpdateView(TenantFormMixin, UpdateView):
    model = StockItem
    form_class = StockItemForm
    template_name = "inventory/item_form.html"
    success_url = reverse_lazy("inventory:item_list")

    def form_valid(self, form):
        messages.success(self.request, "Article mis à jour.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Modifier {self.object.name}"
        ctx["submit_label"] = "Enregistrer"
        return ctx

    def render_to_response(self, context, **response_kwargs):
        # Force le rendu dans le contexte tenant actuel
        # (sinon les querysets filtrés par tenant sont vides au rendu différé)
        response = super().render_to_response(context, **response_kwargs)
        response.render()
        return response


class StockItemDeleteView(TenantSoftDeleteView):
    model = StockItem
    template_name = "inventory/item_confirm_delete.html"

    def get_success_url(self):
        messages.success(self.request, "Article archivé.")
        return reverse_lazy("inventory:item_list")


class StockMovementCreateView(TenantRequiredMixin, View):
    """POST : enregistre un mouvement et met à jour la quantité."""

    def post(self, request, *args, **kwargs):
        item = get_object_or_404(StockItem.objects.all(), pk=kwargs["pk"])
        form = StockMovementForm(request.POST, stock_item=item)
        if not form.is_valid():
            messages.error(request, "Formulaire invalide.")
            return redirect("inventory:item_detail", pk=item.pk)
        try:
            record_movement(
                stock_item=item,
                movement_type=form.cleaned_data["movement_type"],
                quantity=form.cleaned_data["quantity"],
                reason=form.cleaned_data.get("reason", ""),
                unit_price=form.cleaned_data.get("unit_price"),
                created_by=request.user,
            )
            messages.success(request, "Mouvement enregistré.")
        except ValueError as exc:
            messages.error(request, str(exc))
        return redirect("inventory:item_detail", pk=item.pk)


# =====================================================================
# Fournisseurs
# =====================================================================
class SupplierListView(TenantRequiredMixin, ListView):
    model = Supplier
    template_name = "inventory/supplier_list.html"
    context_object_name = "suppliers"
    paginate_by = 20

    def get_queryset(self):
        qs = Supplier.objects.all()
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(phone__icontains=q))
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Fournisseurs"
        ctx["q"] = self.request.GET.get("q", "")
        return ctx


class SupplierCreateView(TenantFormMixin, CreateView):
    model = Supplier
    form_class = SupplierForm
    template_name = "inventory/supplier_form.html"
    success_url = reverse_lazy("inventory:supplier_list")

    def form_valid(self, form):
        messages.success(self.request, "Fournisseur créé.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouveau fournisseur"
        ctx["submit_label"] = "Créer"
        return ctx


class SupplierUpdateView(TenantFormMixin, UpdateView):
    model = Supplier
    form_class = SupplierForm
    template_name = "inventory/supplier_form.html"
    success_url = reverse_lazy("inventory:supplier_list")

    def form_valid(self, form):
        messages.success(self.request, "Fournisseur mis à jour.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Modifier {self.object.name}"
        ctx["submit_label"] = "Enregistrer"
        return ctx


class SupplierDeleteView(TenantSoftDeleteView):
    model = Supplier
    template_name = "inventory/supplier_confirm_delete.html"

    def get_success_url(self):
        messages.success(self.request, "Fournisseur archivé.")
        return reverse_lazy("inventory:supplier_list")

# =====================================================================
# Export CSV
# =====================================================================
from apps.core.csv_export import csv_response


class StockItemExportCSVView(TenantRequiredMixin, View):
    """Export CSV de tous les articles en stock."""

    def get(self, request, *args, **kwargs):
        items = StockItem.objects.select_related("supplier").all().order_by("name")
        rows = [
            [
                item.name,
                item.get_category_display(),
                item.get_unit_display(),
                item.quantity,
                item.threshold_alert,
                item.purchase_price,
                item.supplier.name if item.supplier else "",
                "Oui" if item.is_low_stock else "Non",
            ]
            for item in items
        ]
        return csv_response(
            filename_base="stocks",
            headers=[
                "Article", "Catégorie", "Unité",
                "Quantité", "Seuil d'alerte", "Prix d'achat",
                "Fournisseur", "En alerte",
            ],
            rows=rows,
        )

# =====================================================================
# Entrée de stock avec achat
# =====================================================================
from apps.inventory.forms import StockEntryForm
from apps.inventory.services import record_stock_entry_with_expense


class StockEntryCreateView(TenantRequiredMixin, View):
    """Enregistre une entrée de stock avec option de dépense."""

    template_name = "inventory/stock_entry_form.html"

    def dispatch(self, request, *args, **kwargs):
        self.stock_item = get_object_or_404(
            StockItem.objects.all(), pk=kwargs["pk"]
        )
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, *args, **kwargs):
        form = StockEntryForm(stock_item=self.stock_item)
        return self._render(form)

    def post(self, request, *args, **kwargs):
        form = StockEntryForm(request.POST, stock_item=self.stock_item)
        if form.is_valid():
            try:
                movement = record_stock_entry_with_expense(
                    stock_item=self.stock_item,
                    quantity=form.cleaned_data["quantity"],
                    unit_purchase_price=form.cleaned_data["unit_purchase_price"],
                    create_expense=form.cleaned_data["create_expense"],
                    expense_category=form.cleaned_data.get(
                        "expense_category", Expense.Category.FABRIC
                    ),
                    reason=form.cleaned_data.get("reason", ""),
                    created_by=request.user,
                )
                if movement.expense:
                    messages.success(
                        request,
                        f"Entrée enregistrée : +{movement.quantity} "
                        f"{self.stock_item.get_unit_display()}. "
                        f"Dépense de {movement.expense.amount} FCFA créée.",
                    )
                else:
                    messages.success(
                        request,
                        f"Entrée enregistrée : +{movement.quantity} "
                        f"{self.stock_item.get_unit_display()}.",
                    )
                return redirect("inventory:item_detail", pk=self.stock_item.pk)
            except ValueError as exc:
                form.add_error(None, str(exc))
        return self._render(form)

    def _render(self, form):
        return render(
            self.request,
            self.template_name,
            {
                "page_title": f"Entrée de stock — {self.stock_item.name}",
                "stock_item": self.stock_item,
                "form": form,
            },
        )