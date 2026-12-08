"""URLs de l'app orders."""

from __future__ import annotations

from django.urls import path

from apps.orders import views

app_name = "orders"

urlpatterns = [
    path("", views.OrderListView.as_view(), name="list"),
    path("nouveau/", views.OrderCreateView.as_view(), name="create"),
    path("api/client/<int:client_pk>/measurements/", views.ClientMeasurementsJSONView.as_view(), name="api_client_measurements"),
    path("<int:pk>/", views.OrderDetailView.as_view(), name="detail"),
    path("export/", views.OrderExportCSVView.as_view(), name="export_csv"),
    path("<int:pk>/modifier/", views.OrderUpdateView.as_view(), name="update"),
    path("<int:pk>/supprimer/", views.OrderDeleteView.as_view(), name="delete"),
    path("<int:pk>/pdf/", views.OrderPDFView.as_view(), name="pdf"),
]