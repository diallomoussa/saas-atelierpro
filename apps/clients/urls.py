"""URLs de l'app clients."""

from __future__ import annotations

from django.urls import path

from apps.clients import views

app_name = "clients"

urlpatterns = [
    path("", views.ClientListView.as_view(), name="list"),
    path("nouveau/", views.ClientCreateView.as_view(), name="create"),
    path("export/", views.ClientExportCSVView.as_view(), name="export_csv"),
    path("<int:pk>/", views.ClientDetailView.as_view(), name="detail"),
    path("<int:pk>/modifier/", views.ClientUpdateView.as_view(), name="update"),
    path("<int:pk>/supprimer/", views.ClientDeleteView.as_view(), name="delete"),
]