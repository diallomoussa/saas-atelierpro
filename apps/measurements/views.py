"""Vues de l'app measurements."""

from __future__ import annotations

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.generic import DetailView, ListView, View
from django.views.generic.edit import CreateView

from apps.clients.models import Client
from apps.core.mixins import TenantFormMixin, TenantRequiredMixin
from apps.measurements.forms import MeasurementForm
from apps.measurements.models import Measurement
from apps.measurements.services import (
    ensure_default_garment_types,
    next_measurement_version,
)


class MeasurementListView(TenantRequiredMixin, ListView):
    """Liste les fiches de mesures d'un client."""

    model = Measurement
    template_name = "measurements/list.html"
    context_object_name = "measurements"
    paginate_by = 20

    def dispatch(self, request, *args, **kwargs):
        # Pré-remplit les types de vêtements si nécessaire
        if request.tenant is not None:
            ensure_default_garment_types(request.tenant)
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        self.client_obj = get_object_or_404(
            Client.objects.all(), pk=self.kwargs["client_pk"]
        )
        return Measurement.objects.filter(client=self.client_obj)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["client_obj"] = self.client_obj
        ctx["page_title"] = f"Mesures — {self.client_obj.get_full_name()}"
        return ctx


class MeasurementDetailView(TenantRequiredMixin, DetailView):
    """Fiche détaillée avec historique des versions."""

    model = Measurement
    template_name = "measurements/detail.html"
    context_object_name = "measurement"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        obj = self.object
        ctx["history"] = (
            Measurement.objects.filter(
                client=obj.client, garment_type=obj.garment_type
            )
            .order_by("-version")
            .exclude(pk=obj.pk)
        )
        ctx["field_rows"] = [
            {
                "label": f.get("label", f.get("key")),
                "unit": f.get("unit", ""),
                "value": (obj.values or {}).get(f.get("key"), ""),
            }
            for f in (obj.garment_type.fields_schema or [])
        ]
        ctx["page_title"] = f"Mesures — {obj.garment_type.name} (v{obj.version})"
        return ctx


class MeasurementCreateView(TenantFormMixin, CreateView):
    """Saisie d'une nouvelle fiche de mesures (ou nouvelle version)."""

    model = Measurement
    form_class = MeasurementForm
    template_name = "measurements/form.html"

    def dispatch(self, request, *args, **kwargs):
        if request.tenant is not None:
            ensure_default_garment_types(request.tenant)
        return super().dispatch(request, *args, **kwargs)

    def get_initial(self):
        initial = super().get_initial()
        initial["client"] = get_object_or_404(
            Client.objects.all(), pk=self.kwargs["client_pk"]
        )
        return initial

    def form_valid(self, form):
        client_obj = get_object_or_404(
            Client.objects.all(), pk=self.kwargs["client_pk"]
        )
        form.instance.client = client_obj
        form.instance.tenant = self.request.tenant
        form.instance.version = next_measurement_version(
            client_obj, form.cleaned_data["garment_type"]
        )
        response = super().form_valid(form)
        messages.success(
            self.request,
            f"Fiche de mesures « {form.instance.garment_type.name} » "
            f"(version {form.instance.version}) enregistrée.",
        )
        return response

    def get_success_url(self):
        return reverse("measurements:detail", kwargs={"pk": self.object.pk})

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["client_obj"] = get_object_or_404(
            Client.objects.all(), pk=self.kwargs["client_pk"]
        )
        ctx["page_title"] = "Nouvelle prise de mesures"
        ctx["submit_label"] = "Enregistrer les mesures"
        return ctx


class MeasurementPDFView(TenantRequiredMixin, View):
    """Génère un PDF A4 de la fiche de mesures."""

    def get(self, request, *args, **kwargs):
        measurement = get_object_or_404(Measurement.objects.all(), pk=kwargs["pk"])
        html = render_to_string(
            "measurements/pdf.html",
            {
                "measurement": measurement,
                "client_obj": measurement.client,
                "tenant": request.tenant,
                "field_rows": [
                    {
                        "label": f.get("label", f.get("key")),
                        "unit": f.get("unit", ""),
                        "value": (measurement.values or {}).get(f.get("key"), ""),
                    }
                    for f in (measurement.garment_type.fields_schema or [])
                ],
            },
            request=request,
        )

        from weasyprint import HTML  # import local : évite de charger GTK au boot

        pdf_bytes = HTML(string=html, base_url=request.build_absolute_uri("/")).write_pdf()
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        filename = f"mesures-{measurement.client.get_full_name().replace(' ', '_')}-{measurement.garment_type.name}-v{measurement.version}.pdf"
        response["Content-Disposition"] = f'inline; filename="{filename}"'
        return response