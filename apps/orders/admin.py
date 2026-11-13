"""Administration Django pour les commandes."""

from __future__ import annotations

from django.contrib import admin

from apps.orders.models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    raw_id_fields = ("measurement",)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("reference", "client", "status", "priority", "total_amount", "tenant")
    list_filter = ("status", "priority", "tenant")
    search_fields = ("reference", "client__nom", "client__prenom")
    readonly_fields = ("created_at", "updated_at", "reference", "total_amount")
    raw_id_fields = ("tenant", "client")
    date_hierarchy = "order_date"
    inlines = [OrderItemInline]