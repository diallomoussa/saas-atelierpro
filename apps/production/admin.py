"""Administration Django pour la production."""

from __future__ import annotations

from django.contrib import admin

from apps.production.models import ProductionProgress, ProductionStage


@admin.register(ProductionStage)
class ProductionStageAdmin(admin.ModelAdmin):
    list_display = ("name", "order", "is_active", "tenant")
    list_filter = ("is_active", "tenant")
    search_fields = ("name",)
    readonly_fields = ("created_at", "updated_at")
    raw_id_fields = ("tenant",)
    ordering = ("order", "name")


@admin.register(ProductionProgress)
class ProductionProgressAdmin(admin.ModelAdmin):
    list_display = ("order", "stage", "status", "assigned_to", "tenant")
    list_filter = ("status", "stage", "tenant")
    search_fields = ("order__reference", "stage__name")
    readonly_fields = ("created_at", "updated_at", "started_at", "completed_at")
    raw_id_fields = ("tenant", "order", "stage", "assigned_to")