"""URLs de l'app inventory."""

from __future__ import annotations

from django.urls import path

from apps.inventory import views

app_name = "inventory"

urlpatterns = [
    path("", views.StockItemListView.as_view(), name="item_list"),
    path("articles/nouveau/", views.StockItemCreateView.as_view(), name="item_create"),
    path("articles/<int:pk>/", views.StockItemDetailView.as_view(), name="item_detail"),
    path("articles/<int:pk>/modifier/", views.StockItemUpdateView.as_view(), name="item_update"),
    path("articles/<int:pk>/supprimer/", views.StockItemDeleteView.as_view(), name="item_delete"),
    path(
        "articles/<int:pk>/entree-achat/",
        views.StockEntryCreateView.as_view(),
        name="stock_entry_create",
    ),
    path("articles/<int:pk>/mouvement/", views.StockMovementCreateView.as_view(), name="movement_create"),

    path("fournisseurs/", views.SupplierListView.as_view(), name="supplier_list"),
    path("fournisseurs/nouveau/", views.SupplierCreateView.as_view(), name="supplier_create"),
    path("fournisseurs/<int:pk>/modifier/", views.SupplierUpdateView.as_view(), name="supplier_update"),
    path("fournisseurs/<int:pk>/supprimer/", views.SupplierDeleteView.as_view(), name="supplier_delete"),
    path("export/", views.StockItemExportCSVView.as_view(), name="export_csv"),
]