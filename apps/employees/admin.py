"""Administration Django pour les employés."""

from __future__ import annotations

from django.contrib import admin

from apps.employees.models import Employee, EmployeeGarmentRate, PayrollLine, PayrollPeriod

class EmployeeGarmentRateInline(admin.TabularInline):
    model = EmployeeGarmentRate
    extra = 0
    autocomplete_fields = ["garment_type"]

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("get_full_name", "function", "phone", "is_active", "tenant")
    list_filter = ("function", "is_active", "tenant")
    search_fields = ("first_name", "last_name", "phone")
    readonly_fields = ("created_at", "updated_at")
    raw_id_fields = ("tenant", "user")
    inlines = [EmployeeGarmentRateInline]

    @admin.display(description="Nom")
    def get_full_name(self, obj: Employee) -> str:
        return obj.get_full_name()

@admin.register(PayrollPeriod)
class PayrollPeriodAdmin(admin.ModelAdmin):
    list_display = ("label", "start_date", "end_date", "is_closed", "tenant")
    list_filter = ("is_closed", "tenant")
    search_fields = ("label",)
    readonly_fields = ("created_at", "updated_at", "closed_at", "closed_by")
    raw_id_fields = ("tenant", "closed_by")


@admin.register(PayrollLine)
class PayrollLineAdmin(admin.ModelAdmin):
    list_display = ("period", "employee", "base_amount", "net_due", "paid", "balance", "tenant")
    list_filter = ("period", "tenant")
    search_fields = ("employee__first_name", "employee__last_name")
    readonly_fields = ("created_at", "updated_at", "computed_at", "details")
    raw_id_fields = ("tenant", "period", "employee")