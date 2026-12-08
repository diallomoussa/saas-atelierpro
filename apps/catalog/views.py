"""Vues du catalogue prêt-à-porter (dashboard atelier)."""

from __future__ import annotations
from django.template.loader import render_to_string
from django.contrib import messages
from django.db.models import Q
from django.http import HttpResponse
from django.urls import reverse, reverse_lazy
from django.views.generic import DetailView, ListView, TemplateView, View
from django.views.generic.edit import CreateView, UpdateView

from apps.catalog.forms import PublicCatalogFilterForm, ReadyToWearImageFormSet, ReadyToWearItemForm
from apps.catalog.models import ReadyToWearImage, ReadyToWearItem, ReadyToWearSale
from apps.catalog.services import record_sale
from apps.core.mixins import TenantFormMixin, TenantRequiredMixin, TenantSoftDeleteView

from django.shortcuts import get_object_or_404, redirect, render
from apps.tenants.models import Tenant
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.utils.decorators import method_decorator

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
        ctx = self.get_context_data(form=form)
        images_formset = ctx["images_formset"]

        if not images_formset.is_valid():
            return self.render_to_response(ctx)

        form.instance.tenant = self.request.tenant
        self.object = form.save()

        # Générer les thumbnails pour l'image principale
        if self.object.image:
            from apps.catalog.utils import generate_thumbnails
            generate_thumbnails(self.object.image)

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

        # Générer les thumbnails pour l'image principale
        if self.object.image:
            from apps.catalog.utils import generate_thumbnails
            generate_thumbnails(self.object.image)

        images_formset.instance = self.object
        images_formset.save()

        messages.success(self.request, "Article créé.")
        return redirect(self.success_url)

class ItemDeleteView(TenantSoftDeleteView):
    """Archivage logique d'un article."""

    model = ReadyToWearItem
    template_name = "catalog/item_confirm_delete.html"

    def get_success_url(self):
        messages.success(self.request, f"Article « {self.object.name} » archivé.")
        return reverse("catalog:item_list")

class PublicCatalogView(ListView):
    """Catalogue public avec filtres et tri."""

    model = ReadyToWearItem
    template_name = "catalog/public_list.html"
    context_object_name = "items"
    paginate_by = 24

    def dispatch(self, request, *args, **kwargs):
        self.tenant = get_object_or_404(Tenant, slug=kwargs["tenant_slug"])
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        from django.db.models import Case, DecimalField, F, Q, When

        # Base : produits du tenant, actifs, non supprimés
        qs = ReadyToWearItem.all_objects.filter(
            tenant=self.tenant, is_active=True, is_deleted=False
        )

        # Expression du prix effectif (promo si présente, sinon prix normal)
        sort_price_expr = Case(
            When(
                promotional_price__isnull=False,
                promotional_price__lt=F("price"),
                then=F("promotional_price"),
            ),
            default=F("price"),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        )

        # Appliquer les filtres
        form = PublicCatalogFilterForm(self.request.GET or None, tenant=self.tenant)
        if form.is_valid():
            q = form.cleaned_data.get("q")
            category = form.cleaned_data.get("category")
            subcategory = form.cleaned_data.get("subcategory")
            brand = form.cleaned_data.get("brand")
            price_min = form.cleaned_data.get("price_min")
            price_max = form.cleaned_data.get("price_max")
            availability = form.cleaned_data.get("availability")
            promo = form.cleaned_data.get("promo")

            if q:
                qs = qs.filter(
                    Q(name__icontains=q)
                    | Q(description__icontains=q)
                    | Q(brand__icontains=q)
                    | Q(tags__icontains=q)
                )
            if category:
                qs = qs.filter(category=category)
            if subcategory:
                qs = qs.filter(subcategory_id=subcategory)
            if brand:
                qs = qs.filter(brand=brand)
            if availability == "in_stock":
                qs = qs.filter(stock_quantity__gt=0, is_available=True)
            elif availability == "out_of_stock":
                qs = qs.filter(Q(stock_quantity__lte=0) | Q(is_available=False))
            if promo == "yes":
                qs = qs.filter(
                    promotional_price__isnull=False,
                    promotional_price__lt=F("price"),
                )
            elif promo == "no":
                qs = qs.filter(
                    Q(promotional_price__isnull=True)
                    | Q(promotional_price__gte=F("price"))
                )

            # Prix : filtrer sur l'annotation sort_price
            if price_min is not None or price_max is not None:
                qs = qs.annotate(sort_price=sort_price_expr)
                if price_min is not None:
                    qs = qs.filter(sort_price__gte=price_min)
                if price_max is not None:
                    qs = qs.filter(sort_price__lte=price_max)

        # Tri
        sort = self.request.GET.get("sort", "new")
        if sort == "price_asc":
            qs = qs.annotate(sort_price=sort_price_expr).order_by("sort_price", "name")
        elif sort == "price_desc":
            qs = qs.annotate(sort_price=sort_price_expr).order_by("-sort_price", "name")
        elif sort == "popular":
            qs = qs.order_by("-views_count", "-created_at")
        else:  # new (défaut)
            qs = qs.order_by("-is_featured", "-created_at")

        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["tenant"] = self.tenant
        ctx["page_title"] = f"Boutique — {self.tenant.name}"

        # Form de filtres (lié à la requête GET pour préserver l'état)
        ctx["filter_form"] = PublicCatalogFilterForm(
            self.request.GET or None, tenant=self.tenant
        )

        # Compteur total (après filtres, avant pagination)
        ctx["total_results"] = self.get_queryset().count()

        # Indicateur d'état : au moins un filtre actif ?
        ctx["has_active_filters"] = any(
            self.request.GET.get(k)
            for k in ("q", "category", "subcategory", "brand",
                      "price_min", "price_max", "availability", "promo")
        )

        # Favoris du visiteur (session) — pour afficher les cœurs remplis au chargement
        ctx["favorite_ids"] = _get_favorites(self.request.session, self.tenant)

        return ctx

class PublicHomeView(TemplateView):
    """Page d'accueil enrichie de la vitrine publique.

    Présente plusieurs sections commerciales :
      - À la une
      - Nouveautés
      - Promotions
      - Populaires
      - Catégories
      - Contact
    """

    template_name = "catalog/public_home.html"

    def dispatch(self, request, *args, **kwargs):
        self.tenant = get_object_or_404(Tenant, slug=kwargs["tenant_slug"])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        from datetime import timedelta

        from django.db.models import Count, F, Q
        from django.utils import timezone

        ctx = super().get_context_data(**kwargs)
        tenant = self.tenant
        today = timezone.localdate()

        base_qs = ReadyToWearItem.all_objects.filter(
            tenant=tenant, is_active=True, is_deleted=False
        )

        # À la une
        featured_items = list(
            base_qs.filter(is_featured=True).order_by("-created_at")[:6]
        )

        # Nouveautés
        new_items = list(
            base_qs.filter(
                Q(is_new_until__gte=today)
                | Q(created_at__date__gte=today - timedelta(days=30))
            ).order_by("-created_at")[:6]
        )

        # Promotions
        promotions = list(
            base_qs.filter(
                promotional_price__isnull=False,
                promotional_price__lt=F("price"),
            ).order_by("-created_at")[:6]
        )

        # Populaires
        popular_items = list(
            base_qs.order_by("-views_count", "-created_at")[:6]
        )

        # Catégories avec compteurs
        categories_data = (
            base_qs.values("category")
            .annotate(total=Count("id"))
            .order_by("-total")
        )
        cat_labels = dict(ReadyToWearItem.Category.choices)
        categories = [
            {
                "key": c["category"],
                "label": cat_labels.get(c["category"], c["category"]),
                "count": c["total"],
            }
            for c in categories_data
        ]

        # Collections actives (limité à 6)
        collections = list(
            Collection.all_objects.filter(
                tenant=tenant, is_active=True, is_deleted=False
            ).order_by("order", "name")[:6]
        )
        for c in collections:
            c.products_count_computed = c.products_count

        # NOUVEAU — Récemment consultés (session)
        recent_ids = _get_recently_viewed(self.request.session, tenant)
        recent_items_map = {
            item.pk: item
            for item in ReadyToWearItem.all_objects.filter(
                tenant=tenant, is_active=True, is_deleted=False, pk__in=recent_ids
            )
        }
        recently_viewed = [
            recent_items_map[pk] for pk in reversed(recent_ids) if pk in recent_items_map
        ]

        ctx.update({
            "tenant": tenant,
            "page_title": f"Boutique — {tenant.name}",
            "favorite_ids": _get_favorites(self.request.session, tenant),
            "featured_items": featured_items,
            "new_items": new_items,
            "promotions": promotions,
            "popular_items": popular_items,
            "categories": categories,
            "collections": collections,
            "recently_viewed": recently_viewed,
            "has_products": base_qs.exists(),
        })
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
        from django.db.models import F

        ctx = super().get_context_data(**kwargs)
        tenant = self.tenant
        item = self.object

        # 1) Incrémenter views_count de manière atomique
        ReadyToWearItem.all_objects.filter(pk=item.pk).update(
            views_count=F("views_count") + 1
        )

        # 2) Tracker dans les récemment consultés (session)
        _add_recently_viewed(self.request.session, tenant, item.pk)

        # 3) Produits similaires (même catégorie, exclusions)
        similar_qs = (
            ReadyToWearItem.all_objects.filter(
                tenant=tenant, is_active=True, is_deleted=False,
                category=item.category,
            )
            .exclude(pk=item.pk)
            .order_by("-views_count", "-created_at")[:4]
        )

        ctx.update({
            "tenant": tenant,
            "page_title": item.name,
            "images": item.all_images,
            "similar_items": list(similar_qs),
            "favorite_ids": _get_favorites(self.request.session, tenant),
        })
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

# =====================================================================
# Ventes prêt-à-porter (multi-lignes)
# =====================================================================
from apps.catalog.forms import (
    ReadyToWearSaleForm,
    SaleLineFormSet,
)


class SaleListView(TenantRequiredMixin, ListView):
    """Historique des ventes prêt-à-porter."""

    model = ReadyToWearSale
    template_name = "catalog/sale_list.html"
    context_object_name = "sales"
    paginate_by = 30

    def get_queryset(self):
        return ReadyToWearSale.objects.select_related(
            "client", "sold_by"
        ).prefetch_related("lines__item")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Ventes prêt-à-porter"
        qs = self.get_queryset()
        ctx["total_count"] = qs.count()
        from django.db.models import Sum

        total = qs.aggregate(s=Sum("total_price"))["s"]
        ctx["total_revenue"] = total or 0
        return ctx


class SaleCreateView(TenantRequiredMixin, View):
    """Enregistrement d'une vente multi-lignes."""

    template_name = "catalog/sale_form.html"

    def get(self, request, *args, **kwargs):
        form = ReadyToWearSaleForm(tenant=request.tenant)

        # Pré-sélection d'un article via ?item=<pk>
        initial_lines = []
        preselect_pk = request.GET.get("item")
        if preselect_pk:
            from apps.catalog.models import ReadyToWearItem
            try:
                item = ReadyToWearItem.objects.get(pk=preselect_pk)
                initial_lines = [{
                    "item": item,
                    "quantity": 1,
                    "unit_price": item.price,
                }]
            except ReadyToWearItem.DoesNotExist:
                pass

        formset = SaleLineFormSet(
            initial=initial_lines if initial_lines else None
        )
        return render(
            request,
            self.template_name,
            {
                "page_title": "Nouvelle vente",
                "form": form,
                "formset": formset,
                "submit_label": "Enregistrer la vente",
            },
        )

    def post(self, request, *args, **kwargs):
        form = ReadyToWearSaleForm(request.POST, tenant=request.tenant)
        formset = SaleLineFormSet(request.POST)

        if form.is_valid() and formset.is_valid():
            lines_data = []
            for f in formset:
                if not hasattr(f, "cleaned_data") or not f.cleaned_data:
                    continue
                if f.cleaned_data.get("DELETE"):
                    continue
                item = f.cleaned_data.get("item")
                quantity = f.cleaned_data.get("quantity")
                unit_price = f.cleaned_data.get("unit_price")
                if item and quantity and unit_price is not None:
                    lines_data.append({
                        "item": item,
                        "quantity": quantity,
                        "unit_price": unit_price,
                    })

            if not lines_data:
                form.add_error(None, "Ajoutez au moins un article.")
                return render(
                    request,
                    self.template_name,
                    {
                        "page_title": "Nouvelle vente",
                        "form": form,
                        "formset": formset,
                        "submit_label": "Enregistrer la vente",
                    },
                )

            try:
                sale = record_sale(
                    tenant=request.tenant,
                    lines=lines_data,
                    payment_method=form.cleaned_data["payment_method"],
                    client=form.cleaned_data.get("client"),
                    sold_by=request.user,
                    notes=form.cleaned_data.get("notes", ""),
                )
                messages.success(
                    request,
                    f"Vente {sale.reference} enregistrée ({sale.total_price} FCFA).",
                )
                return redirect("catalog:sale_detail", pk=sale.pk)
            except ValueError as exc:
                form.add_error(None, str(exc))

        return render(
            request,
            self.template_name,
            {
                "page_title": "Nouvelle vente",
                "form": form,
                "formset": formset,
                "submit_label": "Enregistrer la vente",
            },
        )


class SaleDetailView(TenantRequiredMixin, DetailView):
    """Fiche détaillée d'une vente."""

    model = ReadyToWearSale
    template_name = "catalog/sale_detail.html"
    context_object_name = "sale"

    def get_queryset(self):
        return ReadyToWearSale.objects.select_related(
            "client", "sold_by"
        ).prefetch_related("lines__item")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Vente {self.object.reference}"
        ctx["lines"] = self.object.lines.filter(is_deleted=False)
        return ctx


class SaleReceiptPDFView(TenantRequiredMixin, View):
    """Reçu PDF d'une vente prêt-à-porter."""

    def get(self, request, *args, **kwargs):
        sale = get_object_or_404(
            ReadyToWearSale.objects.select_related("client", "sold_by").prefetch_related("lines__item"),
            pk=kwargs["pk"],
        )
        html = render_to_string(
            "catalog/sale_receipt_pdf.html",
            {"sale": sale, "tenant": request.tenant},
            request=request,
        )
        from weasyprint import HTML
        pdf_bytes = HTML(string=html, base_url=request.build_absolute_uri("/")).write_pdf()
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'inline; filename="vente-{sale.reference}.pdf"'
        return response

# =====================================================================
# Ajustement de stock
# =====================================================================
from apps.catalog.forms import StockAdjustForm
from apps.catalog.services import adjust_stock
from apps.accounts.models import User
from django.core.exceptions import PermissionDenied

class StockAdjustView(TenantRequiredMixin, View):
    """Ajustement manuel du stock (Owner / Manager uniquement)."""

    def dispatch(self, request, *args, **kwargs):
        # Vérification du rôle
        if request.user.role not in (User.Role.OWNER, User.Role.MANAGER):
            raise PermissionDenied(
                "Seuls les propriétaires et managers peuvent ajuster le stock."
            )
        return super().dispatch(request, *args, **kwargs)

    def post(self, request, *args, **kwargs):
        item = get_object_or_404(
            ReadyToWearItem.objects.all(), pk=kwargs["pk"]
        )
        form = StockAdjustForm(request.POST)
        if form.is_valid():
            try:
                adjust_stock(
                    item=item,
                    new_quantity=form.cleaned_data["new_quantity"],
                    reason=form.cleaned_data.get("reason", ""),
                    adjusted_by=request.user,
                )
                messages.success(
                    request,
                    f"Stock mis à jour : {form.cleaned_data['new_quantity']} unité(s).",
                )
            except ValueError as exc:
                messages.error(request, str(exc))
        else:
            messages.error(request, "Formulaire invalide.")
        return redirect("catalog:item_detail", pk=item.pk)

# =====================================================================
# Export CSV des ventes
# =====================================================================
from apps.core.csv_export import csv_response


class SaleExportCSVView(TenantRequiredMixin, View):
    """Export CSV de toutes les ventes prêt-à-porter."""

    def get(self, request, *args, **kwargs):
        sales = (
            ReadyToWearSale.objects.select_related("client", "sold_by")
            .prefetch_related("lines__item")
            .all()
            .order_by("-sale_date")
        )
        rows = []
        for s in sales:
            articles = ", ".join(
                f"{line.item.name} ×{line.quantity}"
                for line in s.get_lines()
            )
            rows.append([
                s.reference,
                s.sale_date,
                s.client_display,
                s.get_payment_method_display(),
                s.items_count,
                articles,
                s.total_price,
                s.sold_by.full_name if s.sold_by else "",
            ])
        return csv_response(
            filename_base="ventes",
            headers=[
                "Référence", "Date", "Client", "Mode de paiement",
                "Nb articles", "Détail", "Total (FCFA)", "Vendu par",
            ],
            rows=rows,
        )

# =====================================================================
# Quick view + Favoris (session-based)
# =====================================================================
def _favorites_key(tenant) -> str:
    """Clé de session des favoris, isolée par tenant."""
    return f"favorites_{tenant.pk}"


def _get_favorites(session, tenant) -> list[int]:
    """Récupère la liste des IDs favoris pour ce tenant."""
    return list(session.get(_favorites_key(tenant), []))

def _recent_key(tenant) -> str:
    """Clé de session des produits récemment consultés, isolée par tenant."""
    return f"recently_viewed_{tenant.pk}"


def _get_recently_viewed(session, tenant) -> list[int]:
    """Retourne la liste des IDs récemment consultés (plus récent en dernier)."""
    return list(session.get(_recent_key(tenant), []))


def _add_recently_viewed(session, tenant, item_id: int) -> None:
    """Ajoute un produit en tête de liste, en gardant max 5."""
    key = _recent_key(tenant)
    recent = list(session.get(key, []))
    if item_id in recent:
        recent.remove(item_id)
    recent.append(item_id)
    session[key] = recent[-5:]  # garde les 5 plus récents


class PublicQuickViewJSONView(View):
    """Retourne les données minimales d'un produit pour la modale quick view."""

    def get(self, request, *args, **kwargs):
        tenant = get_object_or_404(Tenant, slug=kwargs["tenant_slug"])
        item = get_object_or_404(
            ReadyToWearItem.all_objects.filter(
                tenant=tenant, is_active=True, is_deleted=False
            ),
            pk=kwargs["item_pk"],
        )

        images = [
            img.image.url for img in item.all_images
        ] if item.all_images else (
            [item.primary_image.url] if item.primary_image else []
        )

        data = {
            "id": item.pk,
            "name": item.name,
            "category": item.get_category_display(),
            "subcategory": item.subcategory.name if item.subcategory else "",
            "brand": item.brand,
            "description": item.description,
            "price_display": f"{item.price:,.0f} FCFA".replace(",", " "),
            "promo_display": (
                f"{item.promotional_price:,.0f} FCFA".replace(",", " ")
                if item.is_on_promotion else ""
            ),
            "has_promo": item.is_on_promotion,
            "discount": item.has_discount,
            "in_stock": item.is_purchasable,
            "images": images,
            "detail_url": reverse(
                "catalog:public_detail", args=[tenant.slug, item.pk]
            ),
            "whatsapp_url": (
                f"https://wa.me/{tenant.tenant_settings.phone.replace(' ', '').replace('+', '')}"
                f"?text=Bonjour%2C%20je%20suis%20int%C3%A9ress%C3%A9(e)%20par%20%3A%20{item.name}"
                if tenant.tenant_settings.phone else ""
            ),
        }
        return JsonResponse(data)


class FavoriteToggleView(View):
    """Toggle un favori en session. Retourne l'état + nombre total."""

    def post(self, request, *args, **kwargs):
        tenant = get_object_or_404(Tenant, slug=kwargs["tenant_slug"])
        item = get_object_or_404(
            ReadyToWearItem.all_objects.filter(
                tenant=tenant, is_active=True, is_deleted=False
            ),
            pk=kwargs["item_pk"],
        )

        key = _favorites_key(tenant)
        favorites = list(request.session.get(key, []))
        item_id = item.pk

        if item_id in favorites:
            favorites.remove(item_id)
            is_favorite = False
        else:
            favorites.append(item_id)
            is_favorite = True

        request.session[key] = favorites

        return JsonResponse({
            "is_favorite": is_favorite,
            "count": len(favorites),
        })


class PublicFavoriteListView(TemplateView):
    """Page des favoris du visiteur (session)."""

    template_name = "catalog/public_favorites.html"

    def dispatch(self, request, *args, **kwargs):
        self.tenant = get_object_or_404(Tenant, slug=kwargs["tenant_slug"])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.tenant

        favorite_ids = _get_favorites(self.request.session, tenant)
        # Conserver l'ordre d'ajout (plus récent en dernier)
        items_map = {
            item.pk: item
            for item in ReadyToWearItem.all_objects.filter(
                tenant=tenant, is_active=True, is_deleted=False, pk__in=favorite_ids
            )
        }
        favorite_items = [items_map[pk] for pk in favorite_ids if pk in items_map]

        # Récemment consultés (session)
        recent_ids = _get_recently_viewed(self.request.session, tenant)
        recent_items_map = {
            item.pk: item
            for item in ReadyToWearItem.all_objects.filter(
                tenant=tenant, is_active=True, is_deleted=False, pk__in=recent_ids
            )
        }
        # Conserver l'ordre : plus récent en premier
        recently_viewed = [
            recent_items_map[pk] for pk in reversed(recent_ids) if pk in recent_items_map
        ]

        ctx.update({
            "tenant": tenant,
            "page_title": f"Mes favoris — {tenant.name}",
            "items": favorite_items,
            "favorites_count": len(favorite_items),
            "favorite_ids": favorite_ids,
            "recently_viewed": recently_viewed,
        })
        return ctx

# =====================================================================
# Collections — Dashboard (CRUD)
# =====================================================================
from apps.catalog.forms import CollectionForm
from apps.catalog.models import Collection
from apps.catalog.services import ensure_default_collections


class CollectionListView(TenantRequiredMixin, ListView):
    """Liste des collections de l'atelier."""

    model = Collection
    template_name = "catalog/collection_list.html"
    context_object_name = "collections"
    paginate_by = 30

    def dispatch(self, request, *args, **kwargs):
        if request.tenant is not None:
            ensure_default_collections(request.tenant)
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        return Collection.objects.all().order_by("order", "name")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Collections"
        # Ajouter le compteur de produits à chaque collection
        for c in ctx["collections"]:
            c.products_count_computed = c.products_count
        return ctx


class CollectionCreateView(TenantFormMixin, CreateView):
    model = Collection
    form_class = CollectionForm
    template_name = "catalog/collection_form.html"
    success_url = reverse_lazy("catalog:collection_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Collection créée.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouvelle collection"
        ctx["submit_label"] = "Créer"
        return ctx


class CollectionUpdateView(TenantFormMixin, UpdateView):
    model = Collection
    form_class = CollectionForm
    template_name = "catalog/collection_form.html"
    success_url = reverse_lazy("catalog:collection_list")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["tenant"] = self.request.tenant
        return kwargs

    def form_valid(self, form):
        messages.success(self.request, "Collection mise à jour.")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Modifier « {self.object.name} »"
        ctx["submit_label"] = "Enregistrer"
        return ctx


class CollectionDeleteView(TenantSoftDeleteView):
    model = Collection
    template_name = "catalog/collection_confirm_delete.html"

    def get_success_url(self):
        messages.success(self.request, "Collection archivée.")
        return reverse_lazy("catalog:collection_list")


# =====================================================================
# Collections — Public
# =====================================================================
class PublicCollectionListView(TemplateView):
    """Liste des collections publiques."""

    template_name = "catalog/public_collection_list.html"

    def dispatch(self, request, *args, **kwargs):
        self.tenant = get_object_or_404(Tenant, slug=kwargs["tenant_slug"])
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.tenant
        ensure_default_collections(tenant)
        collections = Collection.all_objects.filter(
            tenant=tenant, is_active=True, is_deleted=False
        ).order_by("order", "name")

        # Annoter avec le compte de produits
        collections_list = []
        for c in collections:
            c.products_count_computed = c.products_count
            collections_list.append(c)

        ctx.update({
            "tenant": tenant,
            "page_title": f"Collections — {tenant.name}",
            "collections": collections_list,
        })
        return ctx


class PublicCollectionDetailView(TemplateView):
    """Page publique d'une collection."""

    template_name = "catalog/public_collection_detail.html"

    def dispatch(self, request, *args, **kwargs):
        self.tenant = get_object_or_404(Tenant, slug=kwargs["tenant_slug"])
        self.collection = get_object_or_404(
            Collection.all_objects.filter(
                tenant=self.tenant, is_active=True, is_deleted=False
            ),
            slug=kwargs["collection_slug"],
        )
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        tenant = self.tenant
        collection = self.collection

        items = list(collection.get_products())

        ctx.update({
            "tenant": tenant,
            "collection": collection,
            "items": items,
            "page_title": f"{collection.name} — {tenant.name}",
            "favorite_ids": _get_favorites(self.request.session, tenant),
        })
        return ctx