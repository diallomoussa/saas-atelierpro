"""Vues du catalogue prêt-à-porter (dashboard atelier)."""

from __future__ import annotations

from django.contrib import messages
from django.db.models import Q
from django.urls import reverse, reverse_lazy
from django.views.generic import DetailView, ListView, TemplateView
from django.views.generic.edit import CreateView, UpdateView

from apps.catalog.forms import ReadyToWearImageFormSet, ReadyToWearItemForm
from apps.catalog.models import ReadyToWearImage, ReadyToWearItem
from apps.core.mixins import TenantFormMixin, TenantRequiredMixin, TenantSoftDeleteView

from django.shortcuts import get_object_or_404, redirect
from apps.tenants.models import Tenant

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
    model = ReadyToWearItem
    form_class = ReadyToWearItemForm
    template_name = "catalog/item_form.html"
    success_url = reverse_lazy("catalog:item_list")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouvel article"
        ctx["submit_label"] = "Créer"
        if self.request.POST:
            ctx["images_formset"] = ReadyToWearImageFormSet(
                self.request.POST, self.request.FILES, instance=self.object
            )
        else:
            ctx["images_formset"] = ReadyToWearImageFormSet(instance=self.object)
        return ctx

    def form_valid(self, form):
        # 1. Valider d'abord le formset
        ctx = self.get_context_data(form=form)
        images_formset = ctx["images_formset"]

        if not images_formset.is_valid():
            # Le template affichera les erreurs du formset
            return self.render_to_response(ctx)

        # 2. Valider le formulaire principal (déjà validé par CreateView, mais on assigne tenant)
        form.instance.tenant = self.request.tenant
        self.object = form.save()

        # 3. Associer le formset au nouvel objet + sauvegarder
        images_formset.instance = self.object
        images_formset.save()

        messages.success(self.request, "Article créé.")
        return redirect(self.success_url)


class ItemUpdateView(TenantFormMixin, UpdateView):
    model = ReadyToWearItem
    form_class = ReadyToWearItemForm
    template_name = "catalog/item_form.html"
    success_url = reverse_lazy("catalog:item_list")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Modifier {self.object.name}"
        ctx["submit_label"] = "Enregistrer"
        if self.request.POST:
            ctx["images_formset"] = ReadyToWearImageFormSet(
                self.request.POST, self.request.FILES, instance=self.object
            )
        else:
            ctx["images_formset"] = ReadyToWearImageFormSet(instance=self.object)
        return ctx

    def form_valid(self, form):
        ctx = self.get_context_data(form=form)
        images_formset = ctx["images_formset"]

        if not images_formset.is_valid():
            return self.render_to_response(ctx)

        form.instance.tenant = self.request.tenant
        self.object = form.save()
        images_formset.instance = self.object
        images_formset.save()

        messages.success(self.request, "Article mis à jour.")
        return redirect(self.success_url)

class ItemDeleteView(TenantSoftDeleteView):
    """Archivage logique d'un article."""

    model = ReadyToWearItem
    template_name = "catalog/item_confirm_delete.html"

    def get_success_url(self):
        messages.success(self.request, f"Article « {self.object.name} » archivé.")
        return reverse("catalog:item_list")

class PublicCatalogView(ListView):
    """Catalogue public, visible par les visiteurs (non authentifiés)."""

    model = ReadyToWearItem
    template_name = "catalog/public_list.html"
    context_object_name = "items"
    paginate_by = 24

    def dispatch(self, request, *args, **kwargs):
        self.tenant = get_object_or_404(Tenant, slug=kwargs["tenant_slug"])
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return ReadyToWearItem.all_objects.filter(
            tenant=self.tenant, is_active=True, is_deleted=False
        ).select_related().order_by("-is_featured", "-created_at")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["tenant"] = self.tenant
        ctx["page_title"] = f"Catalogue — {self.tenant.name}"
        return ctx


class PublicItemDetailView(DetailView):
    """Fiche produit publique avec galerie."""

    model = ReadyToWearItem
    template_name = "catalog/public_detail.html"
    context_object_name = "item"
    pk_url_kwarg = "item_pk"

    def dispatch(self, request, *args, **kwargs):
        self.tenant = get_object_or_404(Tenant, slug=kwargs["tenant_slug"])
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return ReadyToWearItem.all_objects.filter(
            tenant=self.tenant, is_active=True, is_deleted=False
        ).prefetch_related("gallery_images")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["tenant"] = self.tenant
        ctx["page_title"] = self.object.name
        ctx["images"] = self.object.all_images
        return ctx

class ItemDetailView(TenantRequiredMixin, DetailView):
    """Fiche article côté admin (aperçu + actions)."""
    model = ReadyToWearItem
    template_name = "catalog/item_detail.html"
    context_object_name = "item"

    def get_queryset(self):
        return ReadyToWearItem.objects.prefetch_related("gallery_images")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = self.object.name
        return ctx