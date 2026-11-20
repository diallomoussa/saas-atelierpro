"""URLs de l'app catalog (dashboard atelier)."""

from __future__ import annotations

from django.urls import path

from apps.catalog import views

app_name = "catalog"

urlpatterns = [
    path("", views.ItemListView.as_view(), name="item_list"),
    path("nouveau/", views.ItemCreateView.as_view(), name="item_create"),
    path("<int:pk>/modifier/", views.ItemUpdateView.as_view(), name="item_update"),
    path("<int:pk>/supprimer/", views.ItemDeleteView.as_view(), name="item_delete"),
]