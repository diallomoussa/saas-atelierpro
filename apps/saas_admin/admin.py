"""Admin Django pour le journal d'audit SaaS."""

from __future__ import annotations

from django.contrib import admin

from apps.saas_admin.models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ("created_at", "action", "actor", "tenant", "ip")
    list_filter = ("action",)
    search_fields = ("description", "actor__email", "tenant__name")
    readonly_fields = ("tenant", "actor", "action", "description", "metadata", "ip", "created_at")
    date_hierarchy = "created_at"

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False