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

    - Non authentifié → redirection vers login.
    - Admin SaaS (tenant=None) → redirection vers la console SaaS.
    - Autre utilisateur sans tenant → 403.
    """

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        if getattr(request, "tenant", None) is None:
            if getattr(request.user, "is_saas_admin", False):
                messages.info(
                    request,
                    "Vous êtes connecté en tant qu'administrateur SaaS. "
                    "Utilisez la console éditeur pour administrer la plateforme.",
                )
                return redirect("/saas-admin/dashboard/")
            raise PermissionDenied("Aucun atelier associé à cette requête.")

        return super().dispatch(request, *args, **kwargs)


class RoleRequiredMixin(AccessMixin):
    allowed_roles: tuple[str, ...] = ()

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()

        if getattr(request, "tenant", None) is None:
            if getattr(request.user, "is_saas_admin", False):
                messages.info(
                    request,
                    "Vous êtes connecté en tant qu'administrateur SaaS. "
                    "Utilisez la console éditeur pour administrer la plateforme.",
                )
                return redirect("/saas-admin/dashboard/")
            raise PermissionDenied("Aucun atelier associé à cette requête.")

        user_role = getattr(request.user, "role", None)
        if user_role not in self.allowed_roles:
            raise PermissionDenied("Rôle insuffisant pour cette action.")
        return super().dispatch(request, *args, **kwargs)


class TenantFormMixin(TenantRequiredMixin):
    def form_valid(self, form):
        form.instance.tenant = self.request.tenant
        return super().form_valid(form)


class TenantSoftDeleteView(TenantRequiredMixin, View):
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
        self.object = self.get_object()
        context = self.get_context_data(object=self.object)
        return render(request, self.template_name, context)

    def post(self, request, *args, **kwargs):
        self.object = self.get_object()
        self.object.soft_delete()
        return redirect(self.get_success_url())

class QuotaRequiredMixin:
    """Bloque la création si le quota du plan est atteint."""
    quota_resource: str = ""

    def dispatch(self, request, *args, **kwargs):
        if self.quota_resource and request.user.is_authenticated and request.user.tenant:
            from apps.tenants.services import check_quota
            allowed, message = check_quota(request.user.tenant, self.quota_resource)
            if not allowed:
                from django.contrib import messages
                from django.shortcuts import redirect
                messages.error(request, message)
                return redirect("tenants:subscription")
        return super().dispatch(request, *args, **kwargs)