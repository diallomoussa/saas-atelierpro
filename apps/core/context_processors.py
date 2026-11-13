"""Context processors : expose des variables aux templates."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:  # pragma: no cover
    from django.http import HttpRequest


def tenant(request: "HttpRequest") -> dict:
    """Expose `current_tenant` et le compteur de notifications non lues."""
    user = getattr(request, "user", None)
    unread = 0
    if user is not None and getattr(user, "is_authenticated", False):
        tenant = getattr(request, "tenant", None)
        if tenant is not None:
            try:
                from apps.notifications.models import Notification

                unread = Notification.all_objects.filter(
                    tenant=tenant,
                    recipient=user,
                    is_read=False,
                    is_deleted=False,
                ).count()
            except Exception:  # noqa: BLE001 — table absente avant migration
                unread = 0
    return {
        "current_tenant": getattr(request, "tenant", None),
        "unread_notifications_count": unread,
    }