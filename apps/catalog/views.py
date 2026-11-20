"""Vues du catalogue prêt-à-porter (dashboard atelier)."""

from __future__ import annotations

from django.contrib import messages
from django.db.models import Q
from django.urls import reverse
from django.views.generic import ListView
from django.views.generic.edit import CreateView, UpdateView

from apps.catalog.forms import ReadyToWearItemForm
from apps.catalog.models import ReadyToWearItem
from apps.core.mixins import TenantFormMixin, TenantRequiredMixin, TenantSoftDeleteView


class ItemListView(TenantRequiredMixin, ListView):
    """Liste des articles prêt-à-porter de l'atelier."""

    model = ReadyToWearItem
    template_name = "catalog/item_list.html"
    context_object_name = "items"
    paginate_by = 24

    def get_queryset(self):
        qs = ReadyToWearItem.objects.all()
        q = self.request.GET.get("q", "").strip()
        category = self.request.GET.get("category", "")
        status = self.request.GET.get("status", "")

        if q:
            qs = qs.filter(
                Q(name__icontains=q)
                | Q(description__icontains=q)
                | Q(tags__icontains=q)
            )
        if category:
            qs = qs.filter(category=category)
        if status == "active":
            qs = qs.filter(is_active=True)
        elif status == "inactive":
            qs = qs.filter(is_active=False)
        elif status == "unavailable":
            qs = qs.filter(is_available=False)
        elif status == "featured":
            qs = qs.filter(is_featured=True)

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Catalogue"
        ctx["q"] = self.request.GET.get("q", "")
        ctx["category"] = self.request.GET.get("category", "")
        ctx["status"] = self.request.GET.get("status", "")
        ctx["categories"] = ReadyToWearItem.Category.choices
        ctx["total_count"] = ReadyToWearItem.objects.count()
        ctx["active_count"] = ReadyToWearItem.objects.filter(is_active=True).count()
        ctx["featured_count"] = ReadyToWearItem.objects.filter(is_featured=True).count()
        return ctx


class ItemCreateView(TenantFormMixin, CreateView):
    """Ajout d'un nouvel article au catalogue."""

    model = ReadyToWearItem
    form_class = ReadyToWearItemForm
    template_name = "catalog/item_form.html"

    def form_valid(self, form):
        messages.success(self.request, f"Article « {form.instance.name} » ajouté au catalogue.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("catalog:item_list")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouvel article"
        ctx["submit_label"] = "Ajouter au catalogue"
        return ctx


class ItemUpdateView(TenantFormMixin, UpdateView):
    """Édition d'un article du catalogue."""

    model = ReadyToWearItem
    form_class = ReadyToWearItemForm
    template_name = "catalog/item_form.html"

    def form_valid(self, form):
        messages.success(self.request, f"Article « {form.instance.name} » mis à jour.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("catalog:item_list")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Modifier « {self.object.name} »"
        ctx["submit_label"] = "Enregistrer les modifications"
        return ctx


class ItemDeleteView(TenantSoftDeleteView):
    """Archivage logique d'un article."""

    model = ReadyToWearItem
    template_name = "catalog/item_confirm_delete.html"

    def get_success_url(self):
        messages.success(self.request, f"Article « {self.object.name} » archivé.")
        return reverse("catalog:item_list")