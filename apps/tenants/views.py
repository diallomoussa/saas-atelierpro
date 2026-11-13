"""Vues des paramètres d'atelier."""

from __future__ import annotations

from django.contrib import messages
from django.shortcuts import redirect
from django.views.generic import TemplateView

from apps.accounts.models import User
from apps.core.mixins import RoleRequiredMixin
from apps.tenants.forms import TenantNameForm, TenantSettingsForm


class GeneralSettingsView(RoleRequiredMixin, TemplateView):
    """Édition des paramètres généraux de l'atelier."""

    template_name = "settings/general.html"
    allowed_roles = (User.Role.OWNER, User.Role.MANAGER)

    def get(self, request, *args, **kwargs):
        ctx = self._build_context()
        return self.render_to_response(ctx)

    def post(self, request, *args, **kwargs):
        name_form = TenantNameForm(request.POST, instance=request.tenant)
        settings_form = TenantSettingsForm(
            request.POST, request.FILES, instance=request.tenant.tenant_settings
        )
        if name_form.is_valid() and settings_form.is_valid():
            name_form.save()
            settings_form.save()
            messages.success(request, "Paramètres enregistrés.")
            return redirect("tenants:settings_general")
        ctx = self._build_context(name_form=name_form, settings_form=settings_form)
        return self.render_to_response(ctx)

    def _build_context(self, name_form=None, settings_form=None):
        request = self.request
        return {
            "page_title": "Paramètres",
            "active_tab": "general",
            "name_form": name_form or TenantNameForm(instance=request.tenant),
            "settings_form": settings_form
            or TenantSettingsForm(instance=request.tenant.tenant_settings),
        }