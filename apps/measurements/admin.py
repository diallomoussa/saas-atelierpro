"""Administration Django pour les mesures."""

from __future__ import annotations

from django.contrib import admin

from apps.measurements.models import GarmentType, Measurement


@admin.register(GarmentType)
class GarmentTypeAdmin(admin.ModelAdmin):
    list_display = ("name", "tenant", "field_count", "order")
    list_filter = ("tenant",)
    search_fields = ("name",)
    readonly_fields = ("created_at", "updated_at")
    raw_id_fields = ("tenant",)


@admin.register(Measurement)
class MeasurementAdmin(admin.ModelAdmin):
    list_display = (
        "client",
        "garment_type",
        "version",
        "tenant",
        "created_at",
    )
    list_filter = ("garment_type", "tenant")
    search_fields = ("client__nom", "client__prenom")
    readonly_fields = ("created_at", "updated_at")
    raw_id_fields = ("tenant", "client", "garment_type")
    date_hierarchy = "created_at"