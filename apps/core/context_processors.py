"""Context processors : expose des variables aux templates."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from django.http import HttpRequest


def tenant(request: "HttpRequest") -> dict:
    """Expose le tenant courant, le compteur de notifications non lues
    et les 5 dernières notifications pour le dropdown cloche.

    Aucune erreur n'est remontée si la table n'existe pas encore
    (avant migrations) : les valeurs par défaut sont renvoyées.
    """
    user = getattr(request, "user", None)
    tenant_obj = getattr(request, "tenant", None)

    unread = 0
    recent = []

    if user is not None and getattr(user, "is_authenticated", False) and tenant_obj is not None:
        try:
            from apps.notifications.models import Notification

            qs = Notification.all_objects.filter(
                tenant=tenant_obj,
                recipient=user,
                is_deleted=False,
            )
            unread = qs.filter(is_read=False).count()
            recent = list(qs.order_by("-created_at")[:5])
        except Exception:  # noqa: BLE001 — table absente avant migration
            unread = 0
            recent = []

    return {
        "current_tenant": tenant_obj,
        "unread_notifications_count": unread,
        "recent_notifications": recent,
    }