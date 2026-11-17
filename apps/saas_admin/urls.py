"""URLs du back-office SaaS."""

from __future__ import annotations

from django.urls import path

from apps.saas_admin import views

app_name = "saas_admin"

urlpatterns = [
    path("dashboard/", views.SaaSHomeView.as_view(), name="dashboard"),

    path("tenants/", views.TenantListView.as_view(), name="tenant_list"),
    path("tenants/<uuid:pk>/", views.TenantDetailView.as_view(), name="tenant_detail"),
    path("tenants/<uuid:pk>/suspendre/", views.TenantSuspendView.as_view(), name="tenant_suspend"),
    path("tenants/<uuid:pk>/reactiver/", views.TenantReactivateView.as_view(), name="tenant_reactivate"),

    path("plans/", views.PlanListView.as_view(), name="plan_list"),
    path("plans/nouveau/", views.PlanCreateView.as_view(), name="plan_create"),
    path("plans/<int:pk>/modifier/", views.PlanUpdateView.as_view(), name="plan_update"),

    path("subscriptions/", views.SubscriptionListView.as_view(), name="subscription_list"),
    path("audit/", views.AuditLogListView.as_view(), name="audit_log"),

    path("tenants/<uuid:tenant_pk>/abonnement/activer/", views.SubscriptionActivateView.as_view(), name="subscription_activate"),
]