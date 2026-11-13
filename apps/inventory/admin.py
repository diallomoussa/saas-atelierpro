"""Administration Django pour l'inventaire."""

from __future__ import annotations

from django.contrib import admin

from apps.inventory.models import StockItem, StockMovement, Supplier


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = ("name", "phone", "tenant")
    list_filter = ("tenant",)
    search_fields = ("name", "phone", "email")
    raw_id_fields = ("tenant",)


@admin.register(StockItem)
class StockItemAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "quantity", "unit", "threshold_alert", "tenant")
    list_filter = ("category", "tenant")
    search_fields = ("name",)
    raw_id_fields = ("tenant", "supplier")


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("stock_item", "movement_type", "quantity", "created_at", "tenant")
    list_filter = ("movement_type", "tenant")
    search_fields = ("stock_item__name", "reason")
    readonly_fields = ("created_at", "updated_at")
    raw_id_fields = ("tenant", "stock_item", "created_by")