"""Agrégations et opérations globales du back-office SaaS."""

from __future__ import annotations

from decimal import Decimal

from django.db.models import Count, Sum
from django.utils import timezone
from dateutil.relativedelta import relativedelta

from apps.accounts.models import User
from apps.clients.models import Client
from apps.orders.models import Order
from apps.saas_admin.models import AuditLog
from apps.tenants.models import Plan, Subscription, Tenant


def log_action(*, actor, action: str, description: str = "", tenant=None, metadata=None, ip=None) -> AuditLog:
    """Enregistre une action d'éditeur dans le journal d'audit."""
    return AuditLog.objects.create(
        tenant=tenant,
        actor=actor,
        action=action,
        description=description,
        metadata=metadata or {},
        ip=ip,
    )


def get_global_kpis() -> dict:
    """Indicateurs consolidés (tous tenants confondus)."""
    today = timezone.localdate()
    month_start = today.replace(day=1)
    last_30 = today - relativedelta(days=30)

    tenants = Tenant.objects.all()
    total = tenants.count()
    by_status = {row["status"]: row["n"] for row in tenants.values("status").annotate(n=Count("id"))}

    # MRR : somme des prix mensuels des abonnements actifs
    active_subs = Subscription.objects.filter(status=Subscription.Status.ACTIVE)
    mrr = active_subs.aggregate(s=Sum("plan__price_monthly"))["s"] or Decimal("0")

    trial_subs = Subscription.objects.filter(
        status=Subscription.Status.TRIAL, is_trial=True
    ).exclude(trial_ends_at__lt=timezone.now())

    new_signups_30d = tenants.filter(created_at__date__gte=last_30).count()

    # Conversion : (abonnements actifs) / (total ateliers ayant eu un essai)
    tenants_with_trial = Subscription.objects.filter(is_trial=True).values("tenant").distinct().count()
    converted = active_subs.values("tenant").distinct().count()
    conversion_rate = (converted / tenants_with_trial * 100) if tenants_with_trial else 0

    return {
        "total_tenants": total,
        "trials": by_status.get(Tenant.Status.TRIAL, 0),
        "active": by_status.get(Tenant.Status.ACTIVE, 0),
        "suspended": by_status.get(Tenant.Status.SUSPENDED, 0),
        "cancelled": by_status.get(Tenant.Status.CANCELLED, 0),
        "mrr": mrr,
        "arr": mrr * 12,
        "trials_running": trial_subs.count(),
        "new_signups_30d": new_signups_30d,
        "conversion_rate": round(conversion_rate, 1),
        "month_label": month_start.strftime("%B %Y"),
    }


def get_tenant_overview(tenant: Tenant) -> dict:
    """Agrégats d'un atelier — sans aucune donnée métier détaillée."""
    users = User.objects.filter(tenant=tenant).count()
    clients = Client.all_objects.filter(tenant=tenant, is_deleted=False).count()
    orders = Order.all_objects.filter(tenant=tenant, is_deleted=False).count()
    revenue = Order.all_objects.filter(
        tenant=tenant, is_deleted=False, status=Order.Status.DELIVERED
    ).aggregate(s=Sum("total_amount"))["s"] or Decimal("0")
    sub = tenant.current_subscription
    return {
        "users": users,
        "clients": clients,
        "orders": orders,
        "revenue_total": revenue,
        "subscription": sub,
    }


def suspend_tenant(*, tenant: Tenant, actor, ip=None) -> None:
    """Suspend un atelier (bloque les connexions futures)."""
    previous = tenant.status
    tenant.status = Tenant.Status.SUSPENDED
    tenant.save(update_fields=["status", "updated_at"])
    log_action(
        actor=actor,
        action=AuditLog.Action.TENANT_SUSPENDED,
        description=f"Atelier {tenant.name} suspendu.",
        tenant=tenant,
        metadata={"previous_status": previous, "new_status": tenant.status},
        ip=ip,
    )


def reactivate_tenant(*, tenant: Tenant, actor, ip=None) -> None:
    """Réactive un atelier suspendu."""
    previous = tenant.status
    tenant.status = Tenant.Status.ACTIVE
    tenant.save(update_fields=["status", "updated_at"])
    log_action(
        actor=actor,
        action=AuditLog.Action.TENANT_REACTIVATED,
        description=f"Atelier {tenant.name} réactivé.",
        tenant=tenant,
        metadata={"previous_status": previous, "new_status": tenant.status},
        ip=ip,
    )