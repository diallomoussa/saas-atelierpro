"""Mixins pour les vues basées classes."""

from __future__ import annotations

from django.contrib import messages
from django.contrib.auth.mixins import AccessMixin
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import redirect, render
from django.views import View


class TenantRequiredMixin(AccessMixin):
    """Exige un utilisateur authentifié ET un tenant résolu.

    Ordre des vérifications :
      1. Non authentifié → handle_no_permission() (302 vers login).
      2. Authentifié sans tenant :
         a. Si admin SaaS → redirect /admin/ + message (confort UX).
         b. Sinon → 403 (compte utilisateur mal configuré).
      3. Sinon → poursuite de la requête.
    """

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        if getattr(request, "tenant", None) is None:
            if getattr(request.user, "is_saas_admin", False):
                messages.info(
                    request,
                    "Vous êtes connecté en tant qu'administrateur SaaS. "
                    "Cet espace est réservé aux ateliers. Utilisez le "
                    "back-office pour administrer la plateforme.",
                )
                return redirect("/admin/")
            raise PermissionDenied("Aucun atelier associé à cette requête.")

        return super().dispatch(request, *args, **kwargs)


class RoleRequiredMixin(AccessMixin):
    """Exige un rôle parmi `allowed_roles` (après auth et tenant)."""

    allowed_roles: tuple[str, ...] = ()

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        if getattr(request, "tenant", None) is None:
            if getattr(request.user, "is_saas_admin", False):
                messages.info(
                    request,
                    "Vous êtes connecté en tant qu'administrateur SaaS. "
                    "Utilisez le back-office pour administrer la plateforme.",
                )
                return redirect("/admin/")
            raise PermissionDenied("Aucun atelier associé à cette requête.")

        user_role = getattr(request.user, "role", None)
        if user_role not in self.allowed_roles:
            raise PermissionDenied("Rôle insuffisant pour cette action.")
        return super().dispatch(request, *args, **kwargs)


class TenantFormMixin(TenantRequiredMixin):
    """Assigne automatiquement `tenant` à l'instance créée/modifiée."""

    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        return super().form_valid(form)


class TenantSoftDeleteView(TenantRequiredMixin, View):
    """Vue autonome de suppression logique (soft delete)."""

    model = None
    template_name = "confirm_delete.html"

    def get_object(self, queryset=None):
        if queryset is None:
            queryset = self.model.objects.all()
        pk = self.kwargs.get("pk")
        try:
            return queryset.get(pk=pk)
        except self.model.DoesNotExist as exc:
            raise Http404("Objet introuvable.") from exc

    def get_context_data(self, **kwargs):
        return kwargs

    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        context = self.get_context_data(object=obj)
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        obj = self.get_object()
        obj.soft_delete()
        return redirect(self.get_success_url())