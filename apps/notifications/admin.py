"""Administration Django pour les notifications."""

from __future__ import annotations

from django.contrib import admin

from apps.notifications.models import Notification


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("title", "recipient", "notification_type", "priority", "is_read", "created_at", "tenant")
    list_filter = ("notification_type", "priority", "is_read", "tenant")
    search_fields = ("title", "message", "recipient__email")
    readonly_fields = ("created_at", "updated_at", "read_at")
    raw_id_fields = ("tenant", "recipient")
    date_hierarchy = "created_at"