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
    # Routes publiques (visiteurs)
    path(
        "boutique/<slug:tenant_slug>/favoris/",
        views.PublicFavoriteListView.as_view(),
        name="public_favorites",
    ),
    path(
        "boutique/<slug:tenant_slug>/api/item/<int:item_pk>/quick-view/",
        views.PublicQuickViewJSONView.as_view(),
        name="public_quick_view_api",
    ),
    path(
        "boutique/<slug:tenant_slug>/api/favorite/<int:item_pk>/toggle/",
        views.FavoriteToggleView.as_view(),
        name="public_favorite_toggle",
    ),
    path("boutique/<slug:tenant_slug>/", views.PublicHomeView.as_view(), name="public_home"),
    path("boutique/<slug:tenant_slug>/tous/", views.PublicCatalogView.as_view(), name="public_list"),
    path("boutique/<slug:tenant_slug>/<int:item_pk>/", views.PublicItemDetailView.as_view(), name="public_detail"),
    path("<int:pk>/", views.ItemDetailView.as_view(), name="item_detail"),

    # Ventes prêt-à-porter
    path("ventes/", views.SaleListView.as_view(), name="sale_list"),
    path("ventes/nouvelle/", views.SaleCreateView.as_view(), name="sale_create"),
    path("ventes/export/", views.SaleExportCSVView.as_view(), name="sale_export"),
    path("ventes/<int:pk>/", views.SaleDetailView.as_view(), name="sale_detail"),
    path("ventes/<int:pk>/recu/", views.SaleReceiptPDFView.as_view(), name="sale_receipt"),
    path("<int:pk>/stock/ajuster/", views.StockAdjustView.as_view(), name="stock_adjust"),
]