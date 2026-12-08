"""URLs de l'app tenants."""

from __future__ import annotations

from django.urls import path

from apps.tenants import views

app_name = "tenants"

urlpatterns = [
    path("general/", views.GeneralSettingsView.as_view(), name="settings_general"),
    path("subscription/", views.SubscriptionView.as_view(), name="subscription"),
]