"""URLs de l'app measurements."""

from __future__ import annotations

from django.urls import path

from apps.measurements import views

app_name = "measurements"

urlpatterns = [
    # Vue d'ensemble
    path("", views.MeasurementIndexView.as_view(), name="index"),
    
    # Flux de création : sélection du client puis saisie
    path("nouveau/", views.MeasurementSelectClientView.as_view(), name="select_client"),
    
    # Types de vêtements
    path("types/", views.GarmentTypeListView.as_view(), name="garment_type_list"),
    path("types/nouveau/", views.GarmentTypeCreateView.as_view(), name="garment_type_create"),
    path("types/<int:pk>/modifier/", views.GarmentTypeUpdateView.as_view(), name="garment_type_update"),
    path("types/<int:pk>/supprimer/", views.GarmentTypeDeleteView.as_view(), name="garment_type_delete"),

    # Mesures par client
    path("client/<int:client_pk>/", views.MeasurementListView.as_view(), name="list"),
    path("client/<int:client_pk>/nouveau/", views.MeasurementCreateView.as_view(), name="create"),
    path("<int:pk>/", views.MeasurementDetailView.as_view(), name="detail"),
    path("<int:pk>/pdf/", views.MeasurementPDFView.as_view(), name="pdf"),
]