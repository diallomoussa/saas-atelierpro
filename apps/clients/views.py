"""Vues de l'app clients."""

from __future__ import annotations

from django.db.models import Q
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import (
    CreateView,
    DetailView,
    ListView,
    UpdateView,
)

from apps.clients.forms import ClientFilterForm, ClientForm
from apps.clients.models import Client
from apps.core.mixins import (
    QuotaRequiredMixin,
    TenantFormMixin,
    TenantRequiredMixin,
    TenantSoftDeleteView,
)


class ClientListView(TenantRequiredMixin, ListView):
    """Liste paginée avec recherche et filtre ville."""

    model = Client
    template_name = "clients/list.html"
    context_object_name = "clients"
    paginate_by = 20

    def get_queryset(self):
        # Client.objects = TenantManager → filtré par tenant courant
        qs = Client.objects.all()

        self.filter_form = ClientFilterForm(self.request.GET or None)
        # Remplit dynamiquement les villes du tenant
        villes = (
            Client.objects.exclude(ville="")
            .values_list("ville", flat=True)
            .distinct()
            .order_by("ville")
        )
        self.filter_form.fields["ville"].choices = [("", "Toutes les villes")] + [
            (v, v) for v in villes
        ]

        if self.filter_form.is_valid():
            q = self.filter_form.cleaned_data.get("q", "").strip()
            ville = self.filter_form.cleaned_data.get("ville", "").strip()
            if q:
                qs = qs.filter(
                    Q(nom__icontains=q)
                    | Q(prenom__icontains=q)
                    | Q(telephone__icontains=q)
                )
            if ville:
                qs = qs.filter(ville=ville)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["filter_form"] = self.filter_form
        ctx["page_title"] = "Clients"
        ctx["total_count"] = self.get_queryset().count()
        return ctx


class ClientDetailView(TenantRequiredMixin, DetailView):
    """Fiche détaillée d'un client."""

    model = Client
    template_name = "clients/detail.html"
    context_object_name = "client"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = self.object.get_full_name()
        return ctx


class ClientCreateView(QuotaRequiredMixin, TenantFormMixin, CreateView):
    """Création d'un client."""

    model = Client
    form_class = ClientForm
    template_name = "clients/form.html"
    quota_resource = "clients"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouveau client"
        ctx["submit_label"] = "Créer le client"
        return ctx


class ClientUpdateView(TenantFormMixin, UpdateView):
    """Édition d'un client."""

    model = Client
    form_class = ClientForm
    template_name = "clients/form.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Modifier {self.object.get_full_name()}"
        ctx["submit_label"] = "Enregistrer les modifications"
        return ctx


class ClientDeleteView(TenantSoftDeleteView):
    """Suppression logique d'un client (confirmation puis soft delete)."""

    model = Client
    template_name = "clients/confirm_delete.html"

    def get_success_url(self):
        from django.contrib import messages

        messages.success(
            self.request,
            "Client supprimé. Son historique reste conservé.",
        )
        return reverse_lazy("clients:list")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Supprimer le client"
        return ctx

# =====================================================================
# Export CSV
# =====================================================================
from apps.core.csv_export import csv_response


class ClientExportCSVView(TenantRequiredMixin, View):
    """Export CSV de tous les clients de l'atelier."""

    def get(self, request, *args, **kwargs):
        clients = Client.objects.all().order_by("nom", "prenom")
        rows = [
            [
                c.get_full_name(),
                c.telephone,
                c.whatsapp,
                c.email,
                c.ville,
                c.get_genre_display(),
                c.adresse.replace("\n", " "),
                c.created_at.date() if c.created_at else None,
            ]
            for c in clients
        ]
        return csv_response(
            filename_base="clients",
            headers=[
                "Nom complet", "Téléphone", "WhatsApp", "Email",
                "Ville", "Genre", "Adresse", "Date d'ajout",
            ],
            rows=rows,
        )