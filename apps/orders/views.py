"""Vues de l'app orders."""

from __future__ import annotations

from django.contrib import messages
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.template.loader import render_to_string
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import DetailView, ListView
from django.views.generic.edit import CreateView, UpdateView

from apps.clients.models import Client
from apps.core.mixins import TenantFormMixin, TenantRequiredMixin, TenantSoftDeleteView, QuotaRequiredMixin
from apps.measurements.models import Measurement
from apps.orders.forms import OrderForm, OrderItemFormSet
from apps.orders.models import Order
from apps.orders.services import generate_order_reference
from apps.production.services import ensure_default_stages, ensure_progress_for_order

class OrderListView(TenantRequiredMixin, ListView):
    model = Order
    template_name = "orders/list.html"
    context_object_name = "orders"
    paginate_by = 20

    def get_queryset(self):
        from django.utils import timezone

        qs = Order.objects.select_related("client").all()
        status = self.request.GET.get("status")
        q = self.request.GET.get("q", "").strip()
        overdue = self.request.GET.get("overdue")

        if status:
            qs = qs.filter(status=status)
        if overdue == "1":
            # Cohérent avec get_dashboard_kpis : seules les commandes en production
            # avec date de livraison dépassée sont "en retard".
            qs = qs.filter(delivery_date__lt=timezone.localdate()).filter(
                status__in=[Order.Status.CONFIRMED, Order.Status.IN_PRODUCTION]
            )
        if q:
            qs = qs.filter(
                Q(reference__icontains=q)
                | Q(client__nom__icontains=q)
                | Q(client__prenom__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Commandes"
        ctx["statuses"] = Order.Status.choices
        ctx["current_status"] = self.request.GET.get("status", "")
        ctx["search_query"] = self.request.GET.get("q", "")
        ctx["is_overdue_filter"] = self.request.GET.get("overdue") == "1"
        return ctx

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Commandes"
        ctx["statuses"] = Order.Status.choices
        ctx["current_status"] = self.request.GET.get("status", "")
        ctx["search_query"] = self.request.GET.get("q", "")
        return ctx


class OrderDetailView(TenantRequiredMixin, DetailView):
    model = Order
    template_name = "orders/detail.html"
    context_object_name = "order"

    def get_queryset(self):
        return Order.objects.select_related("client").prefetch_related(
            "items__measurement__garment_type"
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Commande {self.object.reference}"
        ctx["items"] = self.object.items.filter(is_deleted=False)
        if self.object.status != "draft":
            from apps.employees.models import Employee
            # ✅ Utilisation de all_objects + filtre tenant manuel
            # (TenantManager retourne un queryset vide hors contexte tenant)
            ctx["employees_list"] = Employee.all_objects.filter(
                tenant=self.request.tenant,
                is_active=True,
                is_deleted=False,
            ).order_by("last_name", "first_name")
            ensure_default_stages(self.request.tenant)
            ensure_progress_for_order(self.object)
        else:
            ctx["employees_list"] = []
        return ctx

class OrderCreateView(QuotaRequiredMixin, TenantFormMixin, CreateView):
    model = Order
    form_class = OrderForm
    template_name = "orders/form.html"
    quota_resource = "orders"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouvelle commande"
        ctx["submit_label"] = "Créer la commande"
        if self.request.POST:
            ctx["formset"] = OrderItemFormSet(self.request.POST, instance=self.object)
        else:
            ctx["formset"] = OrderItemFormSet(instance=self.object)
        return ctx

    def form_valid(self, form):
        ctx = self.get_context_data()
        formset = ctx["formset"]
        form.instance.tenant = self.request.tenant
        form.instance.reference = generate_order_reference(self.request.tenant)

        if not formset.is_valid():
            return self.render_to_response(self.get_context_data(form=form))
        self.object = form.save()
        formset.instance = self.object
        formset.save()
        self.object.recalculate_total()
        messages.success(self.request, f"Commande {self.object.reference} créée.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("orders:detail", kwargs={"pk": self.object.pk})


class OrderUpdateView(TenantFormMixin, UpdateView):
    model = Order
    form_class = OrderForm
    template_name = "orders/form.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Modifier {self.object.reference}"
        ctx["submit_label"] = "Enregistrer"
        if self.request.POST:
            ctx["formset"] = OrderItemFormSet(self.request.POST, instance=self.object)
        else:
            ctx["formset"] = OrderItemFormSet(instance=self.object)
        return ctx

    def form_valid(self, form):
        ctx = self.get_context_data()
        formset = ctx["formset"]
        form.instance.tenant = self.request.tenant
        if not formset.is_valid():
            return self.render_to_response(self.get_context_data(form=form))
        self.object = form.save()
        formset.instance = self.object
        formset.save()
        self.object.recalculate_total()
        messages.success(self.request, "Commande mise à jour.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("orders:detail", kwargs={"pk": self.object.pk})


class OrderDeleteView(TenantSoftDeleteView):
    model = Order
    template_name = "orders/confirm_delete.html"

    def get_success_url(self):
        messages.success(self.request, "Commande archivée.")
        return reverse_lazy("orders:list")


class ClientMeasurementsJSONView(TenantRequiredMixin, ListView):
    """Endpoint JSON : mesures d'un client (pour peupler le <select>)."""

    def get(self, request, *args, **kwargs):
        client_id = kwargs.get("client_pk")
        measurements = Measurement.objects.filter(client_id=client_id).select_related("garment_type")
        data = [
            {"id": m.pk, "text": f"{m.garment_type.name} (v{m.version})"}
            for m in measurements
        ]
        return JsonResponse(data, safe=False)


class OrderPDFView(TenantRequiredMixin, ListView):
    template_name = "orders/pdf.html"

    def get(self, request, *args, **kwargs):
        order = get_object_or_404(
            Order.objects.select_related("client").prefetch_related("items__measurement__garment_type"),
            pk=kwargs["pk"],
        )
        from apps.core.qr import qr_data_uri
        public_url = request.build_absolute_uri(order.public_url)
        html = render_to_string(
            "orders/pdf.html",
            {
                "order": order,
                "tenant": request.tenant,
                "qr_uri": qr_data_uri(public_url),
            },
            request=request,
        )
        from weasyprint import HTML
        pdf_bytes = HTML(string=html, base_url=request.build_absolute_uri("/")).write_pdf()
        from django.http import HttpResponse
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        filename = f"commande-{order.reference}.pdf"
        response["Content-Disposition"] = f'inline; filename="{filename}"'
        return response

# =====================================================================
# Export CSV
# =====================================================================
from apps.core.csv_export import csv_response


class OrderExportCSVView(TenantRequiredMixin, View):
    """Export CSV de toutes les commandes de l'atelier."""

    def get(self, request, *args, **kwargs):
        orders = (
            Order.objects.select_related("client").all().order_by("-order_date")
        )
        rows = [
            [
                o.reference,
                o.client.get_full_name(),
                o.get_status_display(),
                o.get_priority_display(),
                o.order_date,
                o.delivery_date,
                o.total_amount,
                o.advance_amount,
                o.balance_due,
            ]
            for o in orders
        ]
        return csv_response(
            filename_base="commandes",
            headers=[
                "Référence", "Client", "Statut", "Priorité",
                "Date commande", "Date livraison",
                "Total (FCFA)", "Payé (FCFA)", "Solde (FCFA)",
            ],
            rows=rows,
        )

# ============================================================
# Suivi public de commande (sans authentification)
# ============================================================

from apps.core.whatsapp import build_whatsapp_link  # noqa: E402


def public_order_tracking(request, token):
    """Suivi public d'une commande via son token UUID (sans authentification)."""
    from django.http import Http404
    from django.shortcuts import render

    from apps.core.context import reset_current_tenant, set_current_tenant

    order = (
        Order.all_objects.filter(public_token=token, is_deleted=False)
        .select_related("tenant", "client")
        .first()
    )
    if order is None:
        raise Http404("Commande introuvable")

    ctx_token = set_current_tenant(order.tenant)
    try:
        tenant_settings = getattr(order.tenant, "tenant_settings", None)
        phone = tenant_settings.phone if tenant_settings else None

        whatsapp_url = ""
        if phone:
            message = f"Bonjour, je consulte ma commande {order.reference}"
            whatsapp_url = build_whatsapp_link(phone, message, default_cc="223")

        context = {
            "order": order,
            "tenant_settings": tenant_settings,
            "total_paid": order.advance_amount,
            "balance_due": order.balance_due,
            "whatsapp_url": whatsapp_url,
        }
        return render(request, "orders/public_tracking.html", context)
    finally:
        reset_current_tenant(ctx_token)
