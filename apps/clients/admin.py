"""Administration Django pour les clients."""

from __future__ import annotations

from django.contrib import admin

from apps.clients.models import Client


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = (
        "get_full_name",
        "telephone",
        "ville",
        "tenant",
        "is_deleted",
        "created_at",
    )
    list_filter = ("is_deleted", "ville", "genre", "tenant")
    search_fields = ("nom", "prenom", "telephone", "email")
    readonly_fields = ("created_at", "updated_at", "deleted_at")
    raw_id_fields = ("tenant",)
    date_hierarchy = "created_at"

    @admin.display(description="Nom complet")
    def get_full_name(self, obj: Client) -> str:
        return obj.get_full_name()