"""Vues des notifications."""

from __future__ import annotations

from django.contrib import messages
from django.db.models import Count
from django.shortcuts import get_object_or_404, redirect
from django.views.generic import ListView, View

from apps.core.mixins import TenantRequiredMixin
from apps.notifications.models import Notification


class NotificationListView(TenantRequiredMixin, ListView):
    model = Notification
    template_name = "notifications/list.html"
    context_object_name = "notifications"
    paginate_by = 30

    def get_queryset(self):
        qs = Notification.objects.filter(recipient=self.request.user)
        mode = self.request.GET.get("mode", "all")
        ntype = self.request.GET.get("type", "")
        if mode == "unread":
            qs = qs.filter(is_read=False)
        if ntype:
            qs = qs.filter(notification_type=ntype)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Notifications"
        ctx["mode"] = self.request.GET.get("mode", "all")
        ctx["current_type"] = self.request.GET.get("type", "")

        qs_all = Notification.objects.filter(recipient=self.request.user)
        ctx["unread_count"] = qs_all.filter(is_read=False).count()

        # Statistiques par type
        type_stats = (
            qs_all.values("notification_type")
            .annotate(total=Count("id"), unread=Count("id", filter=models_Q(is_read=False)))
            .order_by("-total")
        )
        labels_map = dict(Notification.Type.choices)
        ctx["type_stats"] = [
            {
                "code": row["notification_type"],
                "label": labels_map.get(row["notification_type"], row["notification_type"]),
                "total": row["total"],
                "unread": row["unread"],
            }
            for row in type_stats
        ]
        ctx["total_count"] = qs_all.count()
        return ctx


# Import local pour éviter les dépendances circulaires en haut du fichier
def models_Q(*args, **kwargs):
    from django.db.models import Q
    return Q(*args, **kwargs)


class MarkReadView(TenantRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        notif = get_object_or_404(
            Notification.objects.all(), pk=kwargs["pk"], recipient=request.user
        )
        notif.mark_read()
        if notif.link:
            return redirect(notif.link)
        return redirect("notifications:list")


class MarkAllReadView(TenantRequiredMixin, View):
    def post(self, request, *args, **kwargs):
        from django.utils import timezone

        qs = Notification.objects.filter(recipient=request.user, is_read=False)
        count = qs.count()
        qs.update(is_read=True, read_at=timezone.now())
        messages.success(request, f"{count} notification(s) marquée(s) comme lue(s).")
        return redirect("notifications:list")