"""Génération des notifications métier.

Appelée par la commande de gestion `generate_notifications` (cron)
et testable isolément. Aucune notification redondante n'est créée :
la déduplication porte sur (tenant, recipient, type, source_type,
source_id, is_read=False).
"""

from __future__ import annotations

from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import User
from apps.inventory.models import StockItem
from apps.notifications.models import Notification
from apps.orders.models import Order


DEFAULT_DELIVERY_SOON_DAYS = 3


def _recipients_for_tenant(tenant):
    """Owners et managers actifs du tenant."""
    return User.objects.filter(
        tenant=tenant,
        is_active=True,
        role__in=[User.Role.OWNER, User.Role.MANAGER],
    )


def _create_if_not_exists(
    *,
    tenant,
    recipient,
    notification_type: str,
    title: str,
    message: str = "",
    link: str = "",
    source_type: str = "",
    source_id: str = "",
    priority: str = Notification.Priority.INFO,
) -> bool:
    """Crée la notification si aucune identique non-lue n'existe. Retourne True si créée."""
    exists = Notification.all_objects.filter(
        tenant=tenant,
        recipient=recipient,
        notification_type=notification_type,
        source_type=source_type,
        source_id=str(source_id),
        is_read=False,
        is_deleted=False,
    ).exists()
    if exists:
        return False
    Notification.all_objects.create(
        tenant=tenant,
        recipient=recipient,
        notification_type=notification_type,
        title=title,
        message=message,
        link=link,
        source_type=source_type,
        source_id=str(source_id),
        priority=priority,
    )
    return True


def generate_notifications(tenant) -> dict:
    """Génère les notifications pour un tenant.

    Types détectés :
      - Commandes en retard (delivery_date < aujourd'hui, statut non terminal)
      - Livraisons dans les `DEFAULT_DELIVERY_SOON_DAYS` jours
      - Soldes impayés (commandes terminées/livrées avec balance > 0)
      - Stocks critiques (quantity <= threshold_alert)
    """
    today = timezone.localdate()
    soon_limit = today + timedelta(days=DEFAULT_DELIVERY_SOON_DAYS)
    recipients = list(_recipients_for_tenant(tenant))
    if not recipients:
        return {"created": 0, "by_type": {}}

    created = 0
    by_type = {}

    def _emit(**kwargs):
        nonlocal created
        for r in recipients:
            if _create_if_not_exists(tenant=tenant, recipient=r, **kwargs):
                created += 1
                by_type[kwargs["notification_type"]] = by_type.get(kwargs["notification_type"], 0) + 1

    # 1. Commandes en retard
    overdue = Order.all_objects.filter(
        tenant=tenant,
        is_deleted=False,
        delivery_date__lt=today,
    ).exclude(status__in=[Order.Status.DELIVERED, Order.Status.CANCELLED])
    for o in overdue:
        _emit(
            notification_type=Notification.Type.ORDER_OVERDUE,
            title=f"Commande {o.reference} en retard",
            message=f"Livraison prévue le {o.delivery_date.strftime('%d/%m/%Y')} — client {o.client.get_full_name()}.",
            link=reverse("orders:detail", args=[o.pk]),
            source_type="order",
            source_id=str(o.pk),
            priority=Notification.Priority.DANGER,
        )

    # 2. Livraisons imminentes (J à J+3, non en retard)
    upcoming = Order.all_objects.filter(
        tenant=tenant,
        is_deleted=False,
        delivery_date__gte=today,
        delivery_date__lte=soon_limit,
    ).exclude(status__in=[Order.Status.DELIVERED, Order.Status.CANCELLED])
    for o in upcoming:
        _emit(
            notification_type=Notification.Type.DELIVERY_SOON,
            title=f"Livraison imminente : {o.reference}",
            message=f"À livrer le {o.delivery_date.strftime('%d/%m/%Y')} — client {o.client.get_full_name()}.",
            link=reverse("orders:detail", args=[o.pk]),
            source_type="order",
            source_id=str(o.pk),
            priority=Notification.Priority.WARNING,
        )

    # 3. Soldes impayés (commandes terminées/livrées)
    pending = Order.all_objects.filter(
        tenant=tenant,
        is_deleted=False,
        status__in=[Order.Status.COMPLETED, Order.Status.DELIVERED],
    )
    for o in pending:
        if o.balance_due > 0:
            _emit(
                notification_type=Notification.Type.PAYMENT_PENDING,
                title=f"Solde impayé : {o.reference}",
                message=f"{o.balance_due} FCFA restants à régler (client {o.client.get_full_name()}).",
                link=reverse("orders:detail", args=[o.pk]),
                source_type="order",
                source_id=str(o.pk),
                priority=Notification.Priority.WARNING,
            )

    # 4. Stocks critiques
    from django.db.models import F
    low = StockItem.all_objects.filter(
        tenant=tenant, is_deleted=False, quantity__lte=F("threshold_alert")
    )
    for item in low:
        _emit(
            notification_type=Notification.Type.STOCK_LOW,
            title=f"Stock bas : {item.name}",
            message=f"Quantité {item.quantity} {item.get_unit_display()} (seuil {item.threshold_alert}).",
            link=reverse("inventory:item_detail", args=[item.pk]),
            source_type="stock_item",
            source_id=str(item.pk),
            priority=Notification.Priority.WARNING,
        )

    return {"created": created, "by_type": by_type}