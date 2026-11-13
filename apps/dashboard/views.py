"""Vues du tableau de bord."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect, render
from django.views.generic import TemplateView


def root_view(request):
    """Point d'entrée racine `/`.

    - Utilisateur authentifié → redirection vers le tableau de bord.
    - Visiteur anonyme → page d'accueil publique (landing).
    """
    if request.user.is_authenticated:
        return redirect("dashboard:home")
    return render(request, "home.html")


class HomeView(LoginRequiredMixin, TemplateView):
    """Tableau de bord placeholder (Étape 6).

    Sera enrichi à l'Étape 13 avec les indicateurs réels.
    """

    template_name = "dashboard/home.html"

    def dispatch(self, request, *args, **kwargs):
        response = super().dispatch(request, *args, **kwargs)
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Tableau de bord"
        return ctx

    def get(self, request, *args, **kwargs):
        # Un super-admin SaaS n'a pas de tenant → redirection vers l'admin
        if request.user.is_saas_admin and request.tenant is None:
            messages.info(
                request,
                "Vous êtes connecté en tant qu'administrateur SaaS. "
                "Le back-office dédié sera disponible prochainement.",
            )
            return redirect("/admin/")
        # Un utilisateur sans tenant et non SaaS (cas anormal)
        if request.tenant is None:
            messages.error(
                request,
                "Aucun atelier associé à votre compte. Contactez le support.",
            )
            return redirect("accounts:logout")
        return super().get(request, *args, **kwargs)