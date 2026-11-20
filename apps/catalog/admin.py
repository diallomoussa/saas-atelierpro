"""Administration Django pour le catalogue prêt-à-porter."""

from __future__ import annotations

from django.contrib import admin
from django.utils.html import format_html

from apps.catalog.models import ReadyToWearItem


@admin.register(ReadyToWearItem)
class ReadyToWearItemAdmin(admin.ModelAdmin):
    list_display = (
        "thumbnail",
        "name",
        "tenant",
        "category",
        "price_display",
        "is_available",
        "is_active",
        "is_featured",
        "created_at",
    )
    list_filter = (
        "category",
        "is_active",
        "is_available",
        "is_featured",
        "tenant",
    )
    search_fields = ("name", "description", "tags", "tenant__name")
    readonly_fields = ("slug", "created_at", "updated_at", "preview_image")
    raw_id_fields = ("tenant",)
    list_editable = ("is_active", "is_featured")
    date_hierarchy = "created_at"

    fieldsets = (
        ("Identité", {"fields": ("tenant", "name", "slug", "category")}),
        ("Média", {"fields": ("image", "preview_image")}),
        ("Commercial", {"fields": ("price", "is_available", "is_active", "is_featured")}),
        ("Description", {"fields": ("description", "tags")}),
        ("Métadonnées", {"fields": ("created_at", "updated_at")}),
    )

    @admin.display(description="Aperçu")
    def thumbnail(self, obj: ReadyToWearItem) -> str:
        if obj.image:
            return format_html(
                '<img src="{}" style="width: 48px; height: 48px; object-fit: cover; border-radius: 6px;" />',
                obj.image.url,
            )
        return "—"

    @admin.display(description="Aperçu (grand)")
    def preview_image(self, obj: ReadyToWearItem) -> str:
        if obj.image:
            return format_html(
                '<img src="{}" style="max-width: 320px; border-radius: 12px;" />',
                obj.image.url,
            )
        return "Aucune image"

    @admin.display(description="Prix", ordering="price")
    def price_display(self, obj: ReadyToWearItem) -> str:
        return f"{obj.price:,.0f} FCFA".replace(",", " ")