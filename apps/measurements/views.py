"""Vues de l'app measurements."""

from __future__ import annotations

from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.generic import DetailView, ListView, View, ListView
from django.views.generic.edit import CreateView

from apps.clients.models import Client
from apps.core.mixins import TenantFormMixin, TenantRequiredMixin, TenantSoftDeleteView
from apps.measurements.forms import MeasurementForm
from apps.measurements.models import Measurement
from apps.measurements.services import (
    ensure_default_garment_types,
    next_measurement_version,
)
# ---------------------------------------------------------------------
# GarmentType — CRUD
# ---------------------------------------------------------------------
from apps.accounts.models import User  # à placer avec les imports du haut
from apps.core.mixins import RoleRequiredMixin, TenantRequiredMixin
from apps.measurements.forms import (
    FieldRowFormSet,
    GarmentTypeForm,
    MeasurementForm,
)
from apps.measurements.models import GarmentType, Measurement
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.contrib import messages
from django.views import View
from django.db.models import Q
from apps.clients.models import Client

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
        # Aperçu : sur GET, si ?garment_type=X, on l'utilise comme valeur initiale
        # pour que le formulaire regénère les champs dynamiques de ce type.
        gt_id = self.request.GET.get("garment_type")
        if gt_id and self.request.method == "GET":
            initial["garment_type"] = gt_id
        return initial

    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Auto-reload quand l'utilisateur change le type de vêtement :
        # déclenche GET ?garment_type=X et regénère les champs de mesures.
        form.fields["garment_type"].widget.attrs["onchange"] = (
            "window.location.href = window.location.pathname "
            "+ '?garment_type=' + this.value;"
        )
        return form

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
        # Indicateur générique pour le template : le formulaire contient-il
        # au moins un champ dynamique measure_* ?
        ctx["has_measure_fields"] = any(
            k.startswith("measure_") for k in ctx["form"].fields.keys()
        )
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

def _build_schema(formset) -> list[dict]:
    """Construit le JSON `fields_schema` à partir du formset nettoyé."""
    schema = []
    for f in formset:
        if not hasattr(f, "cleaned_data") or not f.cleaned_data:
            continue
        if f.cleaned_data.get("DELETE"):
            continue
        key = f.cleaned_data.get("key", "").strip()
        if not key:
            continue
        schema.append({
            "key": key,
            "label": f.cleaned_data.get("label", "").strip() or key,
            "unit": f.cleaned_data.get("unit", "").strip(),
        })
    return schema


class GarmentTypeListView(RoleRequiredMixin, ListView):
    model = GarmentType
    template_name = "measurements/garment_type_list.html"
    context_object_name = "garment_types"
    allowed_roles = (User.Role.OWNER, User.Role.MANAGER)

    def get_queryset(self):
        return GarmentType.objects.all().order_by("order", "name")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Types de vêtements"
        ctx["active_tab"] = "garments"
        return ctx


class GarmentTypeCreateView(RoleRequiredMixin, View):
    template_name = "measurements/garment_type_form.html"
    allowed_roles = (User.Role.OWNER, User.Role.MANAGER)

    def _render(self, form, formset):
        return render(
            self.request,
            self.template_name,
            {
                "page_title": "Nouveau type de vêtement",
                "active_tab": "garments",
                "form": form,
                "formset": formset,
                "submit_label": "Créer",
            },
        )

    def get(self, request, *args, **kwargs):
        return self._render(GarmentTypeForm(), FieldRowFormSet())

    def post(self, request, *args, **kwargs):
        form = GarmentTypeForm(request.POST)
        formset = FieldRowFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            instance = form.save(commit=False)
            instance.tenant = request.tenant
            instance.fields_schema = _build_schema(formset)
            if not instance.fields_schema:
                form.add_error(None, "Ajoutez au moins un champ de mesure.")
            else:
                instance.save()
                messages.success(request, "Type de vêtement créé.")
                return redirect("measurements:garment_type_list")
        return self._render(form, formset)


class GarmentTypeUpdateView(RoleRequiredMixin, View):
    template_name = "measurements/garment_type_form.html"
    allowed_roles = (User.Role.OWNER, User.Role.MANAGER)

    def _get_object(self) -> GarmentType:
        return get_object_or_404(GarmentType.objects.all(), pk=self.kwargs["pk"])

    def _render(self, form, formset):
        return render(
            self.request,
            self.template_name,
            {
                "page_title": f"Modifier « {self._get_object().name} »",
                "active_tab": "garments",
                "form": form,
                "formset": formset,
                "submit_label": "Enregistrer",
            },
        )

    def get(self, request, *args, **kwargs):
        instance = self._get_object()
        form = GarmentTypeForm(instance=instance)
        initial = [
            {"key": f.get("key", ""), "label": f.get("label", ""), "unit": f.get("unit", "")}
            for f in (instance.fields_schema or [])
        ]
        formset = FieldRowFormSet(initial=initial)
        return self._render(form, formset)

    def post(self, request, *args, **kwargs):
        instance = self._get_object()
        form = GarmentTypeForm(request.POST, instance=instance)
        formset = FieldRowFormSet(request.POST)
        if form.is_valid() and formset.is_valid():
            obj = form.save(commit=False)
            obj.tenant = request.tenant
            obj.fields_schema = _build_schema(formset)
            if not obj.fields_schema:
                form.add_error(None, "Ajoutez au moins un champ de mesure.")
            else:
                obj.save()
                messages.success(request, "Type de vêtement mis à jour.")
                return redirect("measurements:garment_type_list")
        return self._render(form, formset)


class GarmentTypeDeleteView(RoleRequiredMixin, TenantSoftDeleteView):
    model = GarmentType
    template_name = "measurements/garment_type_confirm_delete.html"
    allowed_roles = (User.Role.OWNER, User.Role.MANAGER)

    def get_success_url(self):
        messages.success(self.request, "Type de vêtement archivé.")
        return reverse("measurements:garment_type_list")

class MeasurementIndexView(TenantRequiredMixin, ListView):
    """Vue d'ensemble : toutes les fiches de mesures de l'atelier.

    Permet à l'utilisateur de retrouver rapidement une fiche par client
    ou par type de vêtement, sans devoir ouvrir chaque fiche client.
    """

    model = Measurement
    template_name = "measurements/index.html"
    context_object_name = "measurements"
    paginate_by = 30

    def dispatch(self, request, *args, **kwargs):
        # Pré-remplit les types de vêtements si nécessaire (idempotent).
        if request.tenant is not None:
            ensure_default_garment_types(request.tenant)
        return super().dispatch(request, *args, **kwargs)

    def get_queryset(self):
        qs = Measurement.objects.select_related("client", "garment_type")
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(client__nom__icontains=q)
                | Q(client__prenom__icontains=q)
                | Q(garment_type__name__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Mesures"
        ctx["q"] = self.request.GET.get("q", "")
        ctx["total_count"] = ctx["paginator"].count if ctx.get("paginator") else 0
        return ctx

class MeasurementSelectClientView(TenantRequiredMixin, ListView):
    """Vue intermédiaire : choisir un client pour prendre des mesures."""
    
    model = Client
    template_name = "measurements/select_client.html"
    context_object_name = "clients"
    paginate_by = 20

    def get_queryset(self):
        qs = Client.objects.all()
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(
                Q(nom__icontains=q) | Q(prenom__icontains=q) | Q(telephone__icontains=q)
            )
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Choisir un client"
        ctx["q"] = self.request.GET.get("q", "")
        return ctx