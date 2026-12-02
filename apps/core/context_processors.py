"""Context processors : expose des variables aux templates."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from django.http import HttpRequest


def tenant(request: "HttpRequest") -> dict:
    """Expose `current_tenant`, le compteur et les dernières notifications."""
    user = getattr(request, "user", None)
    unread = 0
    recent = []

    if user is not None and getattr(user, "is_authenticated", False):
        tenant = getattr(request, "tenant", None)
        if tenant is not None:
            try:
                from apps.notifications.models import Notification

                qs = Notification.all_objects.filter(
                    tenant=tenant,
                    recipient=user,
                    is_deleted=False,
                )
                unread = qs.filter(is_read=False).count()
                recent = list(qs.order_by("-created_at")[:5])
            except Exception:  # noqa: BLE001
                unread = 0
                recent = []

    return {
        "current_tenant": getattr(request, "tenant", None),
        "unread_notifications_count": unread,
        "recent_notifications": recent,
    }