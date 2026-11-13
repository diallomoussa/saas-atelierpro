"""Administration Django pour les paiements et dépenses."""

from __future__ import annotations

from django.contrib import admin

from apps.payments.models import Expense, Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("order", "amount", "method", "payment_date", "tenant")
    list_filter = ("method", "tenant", "payment_date")
    search_fields = ("order__reference", "reference")
    readonly_fields = ("created_at", "updated_at", "payment_date")
    raw_id_fields = ("tenant", "order", "received_by")
    date_hierarchy = "payment_date"


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ("category", "description", "amount", "expense_date", "tenant")
    list_filter = ("category", "tenant", "expense_date")
    search_fields = ("description",)
    readonly_fields = ("created_at", "updated_at", "expense_date")
    raw_id_fields = ("tenant",)
    date_hierarchy = "expense_date"