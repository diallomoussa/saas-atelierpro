"""Vues des notifications."""

from __future__ import annotations

from django.contrib import messages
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
        if mode == "unread":
            qs = qs.filter(is_read=False)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["page_title"] = "Notifications"
        ctx["mode"] = self.request.GET.get("mode", "all")
        ctx["unread_count"] = Notification.objects.filter(
            recipient=self.request.user, is_read=False
        ).count()
        return ctx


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