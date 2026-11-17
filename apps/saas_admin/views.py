"""Vues du back-office SaaS (réservées à l'équipe éditeur)."""

from __future__ import annotations

from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.generic import DetailView, ListView, TemplateView, View
from django.views.generic.edit import CreateView, UpdateView

from apps.saas_admin.forms import PlanForm, SubscriptionActivationForm
from apps.saas_admin.models import AuditLog
from apps.saas_admin.permissions import SaaSAdminRequiredMixin
from apps.saas_admin.services import (
    get_global_kpis,
    get_tenant_overview,
    log_action,
    reactivate_tenant,
    suspend_tenant,
)
from apps.tenants.models import Plan, Subscription, Tenant
from django.db.models import Sum
from django.utils import timezone

from apps.tenants.services import subscribe_tenant
from apps.tenants.models import SubscriptionPayment
# =====================================================================
# Dashboard
# =====================================================================
class SaaSHomeView(SaaSAdminRequiredMixin, TemplateView):
    template_name = "saas_admin/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Console SaaS"
        ctx["kpis"] = get_global_kpis()
        ctx["recent_logs"] = AuditLog.objects.select_related("actor", "tenant")[:8]
        ctx["recent_tenants"] = Tenant.objects.order_by("-created_at")[:8]
        return ctx


# =====================================================================
# Ateliers (tenants)
# =====================================================================
class TenantListView(SaaSAdminRequiredMixin, ListView):
    model = Tenant
    template_name = "saas_admin/tenant_list.html"
    context_object_name = "tenants"
    paginate_by = 25

    def get_queryset(self):
        qs = Tenant.objects.all()
        q = self.request.GET.get("q", "").strip()
        status = self.request.GET.get("status")
        if q:
            qs = qs.filter(name__icontains=q) | qs.filter(slug__icontains=q)
        if status:
            qs = qs.filter(status=status)
        return qs.order_by("-created_at")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Ateliers"
        ctx["q"] = self.request.GET.get("q", "")
        ctx["status"] = self.request.GET.get("status", "")
        ctx["status_choices"] = Tenant.Status.choices
        return ctx


class TenantDetailView(SaaSAdminRequiredMixin, DetailView):
    model = Tenant
    template_name = "saas_admin/tenant_detail.html"
    context_object_name = "tenant"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = self.object.name
        ctx["overview"] = get_tenant_overview(self.object)
        
        # Historique des abonnements
        ctx["subscriptions"] = self.object.subscriptions.select_related("plan").order_by("-created_at")
        
        # Historique complet des paiements d'abonnement (tous abonnements confondus)
        from apps.tenants.models import SubscriptionPayment
        ctx["all_payments"] = SubscriptionPayment.objects.filter(
            subscription__tenant=self.object
        ).select_related("subscription__plan").order_by("-paid_at")
        
        # Audit récent
        ctx["logs"] = self.object.audit_logs.select_related("actor")[:10]
        
        return ctx


class TenantSuspendView(SaaSAdminRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        tenant = get_object_or_404(Tenant.objects.all(), pk=kwargs["pk"])
        if tenant.status == Tenant.Status.SUSPENDED:
            messages.info(request, "Cet atelier est déjà suspendu.")
        else:
            suspend_tenant(tenant=tenant, actor=request.user, ip=_get_ip(request))
            messages.success(request, f"Atelier « {tenant.name} » suspendu.")
        return redirect("saas_admin:tenant_detail", pk=tenant.pk)


class TenantReactivateView(SaaSAdminRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        tenant = get_object_or_404(Tenant.objects.all(), pk=kwargs["pk"])
        if tenant.status == Tenant.Status.ACTIVE:
            messages.info(request, "Cet atelier est déjà actif.")
        else:
            reactivate_tenant(tenant=tenant, actor=request.user, ip=_get_ip(request))
            messages.success(request, f"Atelier « {tenant.name} » réactivé.")
        return redirect("saas_admin:tenant_detail", pk=tenant.pk)


# =====================================================================
# Formules tarifaires
# =====================================================================
class PlanListView(SaaSAdminRequiredMixin, ListView):
    model = Plan
    template_name = "saas_admin/plan_list.html"
    context_object_name = "plans"
    paginate_by = 25

    def get_queryset(self):
        return Plan.objects.all().order_by("sort_order", "price_monthly")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Formules tarifaires"
        return ctx


class PlanCreateView(SaaSAdminRequiredMixin, CreateView):
    model = Plan
    form_class = PlanForm
    template_name = "saas_admin/plan_form.html"
    success_url = reverse_lazy("saas_admin:plan_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        log_action(
            actor=self.request.user,
            action=AuditLog.Action.PLAN_CREATED,
            description=f"Formule créée : {self.object.name}.",
            metadata={"plan_id": self.object.pk, "price": str(self.object.price_monthly)},
            ip=_get_ip(self.request),
        )
        messages.success(self.request, "Formule créée.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Nouvelle formule"
        ctx["submit_label"] = "Créer la formule"
        return ctx


class PlanUpdateView(SaaSAdminRequiredMixin, UpdateView):
    model = Plan
    form_class = PlanForm
    template_name = "saas_admin/plan_form.html"
    success_url = reverse_lazy("saas_admin:plan_list")

    def form_valid(self, form):
        response = super().form_valid(form)
        log_action(
            actor=self.request.user,
            action=AuditLog.Action.PLAN_UPDATED,
            description=f"Formule mise à jour : {self.object.name}.",
            metadata={"plan_id": self.object.pk, "price": str(self.object.price_monthly)},
            ip=_get_ip(self.request),
        )
        messages.success(self.request, "Formule mise à jour.")
        return response

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = f"Modifier « {self.object.name} »"
        ctx["submit_label"] = "Enregistrer"
        return ctx


# =====================================================================
# Abonnements
# =====================================================================
class SubscriptionListView(SaaSAdminRequiredMixin, ListView):
    model = Subscription
    template_name = "saas_admin/subscription_list.html"
    context_object_name = "subscriptions"
    paginate_by = 30

    def get_queryset(self):
        qs = Subscription.objects.select_related("tenant", "plan")
        status = self.request.GET.get("status")
        if status:
            qs = qs.filter(status=status)
        return qs.order_by("-created_at")

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Abonnements"
        ctx["status_choices"] = Subscription.Status.choices
        ctx["status"] = self.request.GET.get("status", "")

        # Agrégats pour les cartes KPI
        base = Subscription.objects.all()
        ctx["kpi_total"] = base.count()
        ctx["kpi_active"] = base.filter(status=Subscription.Status.ACTIVE).count()
        ctx["kpi_trial"] = base.filter(status=Subscription.Status.TRIAL).count()
        ctx["kpi_past_due"] = base.filter(status=Subscription.Status.PAST_DUE).count()
        ctx["kpi_mrr"] = (
            base.filter(status=Subscription.Status.ACTIVE)
            .aggregate(s=Sum("plan__price_monthly"))["s"] or 0
        )
        return ctx

# =====================================================================
# Journal d'audit
# =====================================================================
class AuditLogListView(SaaSAdminRequiredMixin, ListView):
    model = AuditLog
    template_name = "saas_admin/audit_log.html"
    context_object_name = "logs"
    paginate_by = 50

    def get_queryset(self):
        qs = AuditLog.objects.select_related("actor", "tenant").order_by("-created_at")
        action = self.request.GET.get("action")
        if action:
            qs = qs.filter(action=action)
        tenant = self.request.GET.get("tenant", "").strip()
        if tenant:
            qs = qs.filter(tenant__name__icontains=tenant) | qs.filter(tenant__slug__icontains=tenant)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Journal d'audit"
        ctx["action_choices"] = AuditLog.Action.choices
        ctx["action_filter"] = self.request.GET.get("action", "")
        ctx["tenant_filter"] = self.request.GET.get("tenant", "")
        ctx["kpi_total"] = AuditLog.objects.count()
        ctx["kpi_today"] = AuditLog.objects.filter(
            created_at__date=timezone.localdate()
        ).count()
        return ctx

# =====================================================================
# Helpers
# =====================================================================
def _get_ip(request) -> str | None:
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")

class SubscriptionActivateView(SaaSAdminRequiredMixin, View):
    """Active ou renouvelle l'abonnement d'un tenant."""

    def get(self, request, *args, **kwargs):
        tenant = get_object_or_404(Tenant.objects.all(), pk=kwargs["tenant_pk"])
        form = SubscriptionActivationForm(tenant=tenant)
        
        # Préparation des données pour le JS
        plans = Plan.objects.filter(is_active=True).order_by("sort_order", "price_monthly")
        plans_data = {str(p.pk): {"monthly": float(p.price_monthly), "yearly": float(p.price_yearly)} for p in plans}
        
        return render(request, "saas_admin/subscription_activate.html", {
            "tenant": tenant,
            "form": form,
            "page_title": "Activer un abonnement",
            "plans_data": plans_data,
        })

    def post(self, request, *args, **kwargs):
        tenant = get_object_or_404(Tenant.objects.all(), pk=kwargs["tenant_pk"])
        form = SubscriptionActivationForm(request.POST, tenant=tenant)
        if not form.is_valid():
            plans = Plan.objects.filter(is_active=True).order_by("sort_order", "price_monthly")
            plans_data = {str(p.pk): {"monthly": float(p.price_monthly), "yearly": float(p.price_yearly)} for p in plans}
            return render(request, "saas_admin/subscription_activate.html", {
                "tenant": tenant,
                "form": form,
                "page_title": "Activer un abonnement",
                "plans_data": plans_data,
            })

        # ... le reste de la méthode post reste inchangé ...
        subscription = subscribe_tenant(
            tenant=tenant,
            plan=form.cleaned_data["plan"],
            period=form.cleaned_data["period"],
            method=form.cleaned_data["method"],
            reference=form.cleaned_data.get("reference", ""),
            notes=form.cleaned_data.get("notes", ""),
        )

        log_action(
            actor=request.user,
            action=AuditLog.Action.SUBSCRIPTION_ACTIVATED,
            description=f"Abonnement activé : {subscription.plan.name} ({subscription.get_status_display()}).",
            tenant=tenant,
            metadata={
                "plan_id": subscription.plan.pk,
                "period": form.cleaned_data["period"],
                "subscription_id": subscription.pk,
            },
            ip=_get_ip(request),
        )
        messages.success(request, f"Abonnement activé pour {tenant.name}.")
        return redirect("saas_admin:tenant_detail", pk=tenant.pk)