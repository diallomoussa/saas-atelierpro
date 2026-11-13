"""Administration Django pour l'app tenants."""

from __future__ import annotations

from django.contrib import admin

from apps.tenants.models import Plan, Subscription, Tenant, TenantSettings


class TenantSettingsInline(admin.StackedInline):
    model = TenantSettings
    can_delete = False
    extra = 0
    max_num = 1


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "status", "has_active_subscription", "created_at")
    list_filter = ("status",)
    search_fields = ("name", "slug")
    readonly_fields = ("id", "slug", "created_at", "updated_at")
    ordering = ("name",)
    inlines = [TenantSettingsInline]

    @admin.display(boolean=True, description="Abonnement actif")
    def has_active_subscription(self, obj: Tenant) -> bool:
        return obj.has_active_subscription


@admin.register(TenantSettings)
class TenantSettingsAdmin(admin.ModelAdmin):
    list_display = ("tenant", "currency", "phone", "email", "updated_at")
    list_filter = ("currency",)
    search_fields = ("tenant__name", "phone", "email")
    readonly_fields = ("created_at", "updated_at")
    autocomplete_fields = ()


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "slug",
        "price_monthly",
        "price_yearly",
        "is_active",
        "sort_order",
    )
    list_filter = ("is_active",)
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("sort_order", "price_monthly")


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = (
        "tenant",
        "plan",
        "status",
        "is_trial",
        "trial_ends_at",
        "current_period_end",
        "created_at",
    )
    list_filter = ("status", "is_trial", "plan")
    search_fields = ("tenant__name", "plan__name")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)
    raw_id_fields = ("tenant", "plan")
    date_hierarchy = "created_at"