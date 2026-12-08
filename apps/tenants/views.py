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

class SubscriptionExpiredView(TemplateView):
    """Page affichée quand l'abonnement de l'atelier est expiré.

    Accessible même si l'enforcement est actif (path exempté).
    """

    template_name = "tenants/subscription_expired.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from django.conf import settings as django_settings

        ctx["page_title"] = "Abonnement expiré"
        ctx["support_phone"] = getattr(
            django_settings, "ATELIERPRO_SUPPORT_PHONE", ""
        )
        ctx["support_whatsapp"] = getattr(
            django_settings, "ATELIERPRO_SUPPORT_WHATSAPP", ""
        )
        ctx["support_email"] = getattr(
            django_settings, "ATELIERPRO_SUPPORT_EMAIL", ""
        )

        # Récupérer l'abonnement courant pour afficher le statut précis
        if self.request.user.is_authenticated:
            tenant = getattr(self.request, "tenant", None)
            if tenant:
                ctx["tenant"] = tenant
                ctx["subscription"] = tenant.current_subscription

        return ctx

class SubscriptionView(TemplateView):
    """Page 'Mon abonnement' : statut, formule, historique, contact."""

    template_name = "tenants/subscription.html"

    def dispatch(self, request, *args, **kwargs):
        # Accessible à tous les utilisateurs connectés d'un atelier.
        # (pas de restriction de rôle : un employé peut aussi consulter)
        from django.contrib.auth.mixins import LoginRequiredMixin

        if not request.user.is_authenticated:
            from django.shortcuts import redirect

            return redirect("accounts:login")

        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        from django.conf import settings as django_settings
        from apps.tenants.models import Plan

        tenant = self.request.tenant
        ctx["page_title"] = "Mon abonnement"
        ctx["tenant"] = tenant
        ctx["subscription"] = tenant.current_subscription if tenant else None
        ctx["history"] = (
            tenant.subscriptions.select_related("plan").order_by("-created_at")
            if tenant else []
        )
        ctx["available_plans"] = Plan.objects.filter(is_active=True).order_by(
            "sort_order", "price_monthly"
        )
        ctx["support_phone"] = getattr(django_settings, "ATELIERPRO_SUPPORT_PHONE", "")
        ctx["support_whatsapp"] = getattr(django_settings, "ATELIERPRO_SUPPORT_WHATSAPP", "")
        ctx["support_email"] = getattr(django_settings, "ATELIERPRO_SUPPORT_EMAIL", "")
        return ctx

# =====================================================================
# robots.txt
# =====================================================================
from django.http import HttpResponse
from django.views.decorators.http import require_GET


@require_GET
def robots_txt(request):
    """Retourne un robots.txt propre autorisant l'indexation des pages publiques."""
    from django.conf import settings

    base_url = request.build_absolute_uri("/").rstrip("/")

    lines = [
        "User-agent: *",
        "Allow: /",
        "",
        "# Pages privées (interdites)",
        "Disallow: /accounts/",
        "Disallow: /dashboard/",
        "Disallow: /clients/",
        "Disallow: /orders/",
        "Disallow: /payments/",
        "Disallow: /production/",
        "Disallow: /inventory/",
        "Disallow: /employees/",
        "Disallow: /notifications/",
        "Disallow: /settings/",
        "Disallow: /saas-admin/",
        "Disallow: /admin/",
        "",
        f"Sitemap: {base_url}/sitemap.xml",
    ]
    return HttpResponse("\n".join(lines), content_type="text/plain")