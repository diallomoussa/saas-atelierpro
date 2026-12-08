"""Administration Django pour le catalogue prêt-à-porter."""

from __future__ import annotations

from django.contrib import admin
from django.utils.html import format_html

from apps.catalog.models import Collection, ReadyToWearItem, ReadyToWearSale, ReadyToWearSaleLine, Subcategory


@admin.register(ReadyToWearItem)
class ReadyToWearItemAdmin(admin.ModelAdmin):
    list_display = (
        "name", "category", "subcategory", "brand",
        "price", "promotional_price", "stock_quantity",
        "is_available", "is_active", "is_featured", "tenant",
    )
    list_filter = (
        "category", "subcategory", "brand",
        "is_available", "is_active", "is_featured", "tenant",
    )
    search_fields = ("name", "description", "tags", "brand")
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

class ReadyToWearSaleLineInline(admin.TabularInline):
    model = ReadyToWearSaleLine
    extra = 0
    raw_id_fields = ("item",)
    fields = ("item", "quantity", "unit_price")


# Enregistrer l'inline sur ReadyToWearSaleAdmin
@admin.register(ReadyToWearSale)
class ReadyToWearSaleAdmin(admin.ModelAdmin):
    list_display = ("reference", "sale_date", "client", "payment_method", "total_price", "tenant")
    list_filter = ("payment_method", "tenant", "sale_date")
    search_fields = ("reference", "client__nom", "client__prenom")
    readonly_fields = ("reference", "total_price", "created_at", "updated_at")
    raw_id_fields = ("tenant", "client", "sold_by")
    date_hierarchy = "sale_date"
    inlines = [ReadyToWearSaleLineInline]

@admin.register(Subcategory)
class SubcategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "order", "tenant")
    list_filter = ("category", "tenant")
    search_fields = ("name", "slug")
    readonly_fields = ("slug", "created_at", "updated_at")
    raw_id_fields = ("tenant",)
    ordering = ("category", "order", "name")

@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ("name", "auto_rule", "order", "is_active", "tenant")
    list_filter = ("auto_rule", "is_active", "tenant")
    search_fields = ("name", "slug")
    readonly_fields = ("slug", "created_at", "updated_at")
    raw_id_fields = ("tenant",)
    filter_horizontal = ("products",)
    ordering = ("order", "name")