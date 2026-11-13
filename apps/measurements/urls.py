"""URLs de l'app measurements."""

from __future__ import annotations

from django.urls import path

from apps.measurements import views

app_name = "measurements"

urlpatterns = [
    path(
        "client/<int:client_pk>/",
        views.MeasurementListView.as_view(),
        name="list",
    ),
    path(
        "client/<int:client_pk>/nouveau/",
        views.MeasurementCreateView.as_view(),
        name="create",
    ),
    path("<int:pk>/", views.MeasurementDetailView.as_view(), name="detail"),
    path("<int:pk>/pdf/", views.MeasurementPDFView.as_view(), name="pdf"),
]