"""Administration Django pour les employés."""

from __future__ import annotations

from django.contrib import admin

from apps.employees.models import Employee, EmployeeGarmentRate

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