"""Services métier de l'app tenants.

Cette couche isole la logique métier (règles, dates, statuts) des modèles
et des vues, conformément aux bonnes pratiques Django.
"""

from __future__ import annotations

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.accounts.models import User
from apps.tenants.models import Plan, Subscription, Tenant


DEFAULT_TRIAL_DAYS = 14


def get_current_subscription(tenant: Tenant) -> Subscription | None:
    """Retourne l'abonnement actif ou en essai le plus récent du tenant."""
    return (
        tenant.subscriptions.filter(
            status__in=[Subscription.Status.TRIAL, Subscription.Status.ACTIVE]
        )
        .order_by("-created_at")
        .first()
    )


def create_trial_subscription(
    tenant: Tenant,
    plan: Plan | None = None,
    duration_days: int = DEFAULT_TRIAL_DAYS,
) -> Subscription:
    """Crée un abonnement d'essai gratuit pour le tenant.

    Si `plan` est omis, utilise la première formule active (par ordre
    d'affichage puis prix mensuel croissant). Lève ValueError si aucune
    formule active n'est disponible.
    """
    if plan is None:
        plan = (
            Plan.objects.filter(is_active=True)
            .order_by("sort_order", "price_monthly")
            .first()
        )
        if plan is None:
            raise ValueError(
                "Aucune formule tarifaire active disponible pour créer "
                "un abonnement d'essai."
            )

    now = timezone.now()
    trial_end = now + timedelta(days=duration_days)
    return Subscription.objects.create(
        tenant=tenant,
        plan=plan,
        status=Subscription.Status.TRIAL,
        is_trial=True,
        trial_ends_at=trial_end,
        started_at=now,
        current_period_start=now.date(),
        current_period_end=trial_end.date(),
    )


def activate_subscription(subscription: Subscription) -> Subscription:
    """Active un abonnement (fin d'essai, ou paiement initial)."""
    subscription.status = Subscription.Status.ACTIVE
    subscription.is_trial = False
    subscription.save(
        update_fields=["status", "is_trial", "updated_at"]
    )
    return subscription


def cancel_subscription(subscription: Subscription) -> Subscription:
    """Annule un abonnement immédiatement."""
    subscription.status = Subscription.Status.CANCELLED
    subscription.cancelled_at = timezone.now()
    subscription.save(
        update_fields=["status", "cancelled_at", "updated_at"]
    )
    return subscription


@transaction.atomic
def register_atelier(
    *,
    atelier_name: str,
    owner_email: str,
    owner_password: str,
    owner_first_name: str,
    owner_last_name: str,
    atelier_phone: str = "",
    plan: Plan | None = None,
    trial_days: int = DEFAULT_TRIAL_DAYS,
) -> tuple[Tenant, User, Subscription]:
    """Crée un nouvel atelier et son propriétaire en une transaction.

    Étapes :
      1. Crée le Tenant (→ TenantSettings auto via signal).
      2. Met à jour les paramètres (téléphone atelier si fourni).
      3. Crée le User propriétaire rattaché au tenant.
      4. Crée l'abonnement d'essai gratuit.

    Lève ValueError si aucune formule active n'est disponible, et
    propage les erreurs de création de User (email déjà pris, etc.).
    Tout échec annule l'ensemble (transaction atomique).
    """
    tenant = Tenant.objects.create(name=atelier_name)

    if atelier_phone:
        settings_obj = tenant.tenant_settings
        settings_obj.phone = atelier_phone
        settings_obj.save(update_fields=["phone", "updated_at"])

    user = User.objects.create_user(
        email=owner_email,
        password=owner_password,
        first_name=owner_first_name,
        last_name=owner_last_name,
        tenant=tenant,
        role=User.Role.OWNER,
    )

    subscription = create_trial_subscription(
        tenant, plan=plan, duration_days=trial_days
    )

    return tenant, user, subscription

def subscribe_tenant(
    *,
    tenant,
    plan,
    period: str,  # "monthly" ou "yearly"
    method: str,
    reference: str = "",
    notes: str = "",
):
    """Active ou renouvelle un abonnement pour un tenant.

    - Si un abonnement courant existe : on le met à jour (status=ACTIVE, is_trial=False).
    - Sinon : on en crée un nouveau.
    - On enregistre un SubscriptionPayment tracé.
    - On calcule les dates de période (30 jours ou 365 jours).
    - Le tenant passe en statut ACTIVE.
    """
    from datetime import timedelta

    from apps.tenants.models import SubscriptionPayment

    if period == SubscriptionPayment.Period.MONTHLY:
        amount = plan.price_monthly
        duration = timedelta(days=30)
    elif period == SubscriptionPayment.Period.SEMESTER:
        amount = plan.price_monthly * 6
        duration = timedelta(days=180)
    elif period == SubscriptionPayment.Period.YEARLY:
        amount = plan.price_yearly
        duration = timedelta(days=365)
    else:
        raise ValueError(f"Période invalide : {period}")

    now = timezone.now()
    period_start = now.date()
    period_end = (now + duration).date()

    current = tenant.current_subscription
    if current is None:
        subscription = Subscription.objects.create(
            tenant=tenant,
            plan=plan,
            status=Subscription.Status.ACTIVE,
            is_trial=False,
            started_at=now,
            current_period_start=period_start,
            current_period_end=period_end,
        )
    else:
        subscription = current
        subscription.plan = plan
        subscription.status = Subscription.Status.ACTIVE
        subscription.is_trial = False
        subscription.trial_ends_at = None
        subscription.current_period_start = period_start
        subscription.current_period_end = period_end
        subscription.save(
            update_fields=[
                "plan",
                "status",
                "is_trial",
                "trial_ends_at",
                "current_period_start",
                "current_period_end",
                "updated_at",
            ]
        )

    # Passer le tenant en ACTIVE
    tenant.status = Tenant.Status.ACTIVE
    tenant.save(update_fields=["status", "updated_at"])

    # Tracer le paiement
    SubscriptionPayment.objects.create(
        subscription=subscription,
        amount=amount,
        method=method,
        period=period,
        reference=reference,
        notes=notes,
    )

    return subscription


# ============================================================
# Verification des quotas de plan (v1.3.0)
# ============================================================

from django.utils import timezone


def check_quota(tenant, resource: str) -> tuple[bool, str]:
    """Verifie si un tenant peut creer une ressource supplementaire.

    resource in {"users", "orders", "clients"}.

    Retourne (True, "") si autorise, (False, message) sinon.

    Regles :
    - Pas de subscription -> autorise (SubscriptionMiddleware gere l'acces).
    - Subscription non active/trial -> autorise (middleware gere).
    - Plan avec max_* = None ou 0 -> illimite.
    - Compteur >= limite -> bloque.
    """
    if tenant is None:
        return False, "Aucun atelier associe."

    sub = getattr(tenant, "current_subscription", None)
    if sub is None:
        return True, ""

    if sub.status not in ("active", "trial"):
        return True, ""

    plan = sub.plan
    if plan is None:
        return True, ""

    if resource == "users":
        from apps.accounts.models import User
        current = User.objects.filter(tenant=tenant, is_active=True).count()
        limit = plan.max_users
        suffix = "utilisateurs"
        label = "utilisateurs"

    elif resource == "orders":
        from apps.orders.models import Order
        now = timezone.now()
        current = Order.all_objects.filter(
            tenant=tenant,
            created_at__year=now.year,
            created_at__month=now.month,
            is_deleted=False,
        ).count()
        limit = plan.max_orders_per_month
        suffix = "commandes/mois"
        label = "commandes ce mois-ci"

    elif resource == "clients":
        from apps.clients.models import Client
        current = Client.all_objects.filter(tenant=tenant, is_deleted=False).count()
        limit = plan.max_clients
        suffix = "clients"
        label = "clients"

    else:
        return True, ""

    if limit is None or limit == 0:
        return True, ""

    if current >= limit:
        return False, (
            f"Limite de {limit} {suffix} atteinte pour la formule {plan.name} "
            f"({current}/{limit} {label}). Passez a une formule superieure pour continuer."
        )

    return True, ""
