"""URLs de l'app catalog (dashboard atelier)."""

from __future__ import annotations

from django.urls import path

from apps.catalog import views

app_name = "catalog"

urlpatterns = [
    # ------------------------------------------------------------------
    # DASHBOARD — Articles
    # ------------------------------------------------------------------
    path("", views.ItemListView.as_view(), name="item_list"),
    path("nouveau/", views.ItemCreateView.as_view(), name="item_create"),
    path("<int:pk>/modifier/", views.ItemUpdateView.as_view(), name="item_update"),
    path("<int:pk>/supprimer/", views.ItemDeleteView.as_view(), name="item_delete"),

    # ------------------------------------------------------------------
    # DASHBOARD — Collections
    # ------------------------------------------------------------------
    path("collections/", views.CollectionListView.as_view(), name="collection_list"),
    path("collections/nouvelle/", views.CollectionCreateView.as_view(), name="collection_create"),
    path("collections/<int:pk>/modifier/", views.CollectionUpdateView.as_view(), name="collection_update"),
    path("collections/<int:pk>/supprimer/", views.CollectionDeleteView.as_view(), name="collection_delete"),

    # ------------------------------------------------------------------
    # ROUTES PUBLIQUES — Favoris & API
    # ------------------------------------------------------------------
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

    # ------------------------------------------------------------------
    # ROUTES PUBLIQUES — Pages boutique
    # ------------------------------------------------------------------
    path("boutique/<slug:tenant_slug>/", views.PublicHomeView.as_view(), name="public_home"),
    path("boutique/<slug:tenant_slug>/tous/", views.PublicCatalogView.as_view(), name="public_list"),

    # ✅ Collections (AVANT public_detail pour éviter conflit de matching)
    path(
        "boutique/<slug:tenant_slug>/collections/",
        views.PublicCollectionListView.as_view(),
        name="public_collection_list",
    ),
    path(
        "boutique/<slug:tenant_slug>/collections/<slug:collection_slug>/",
        views.PublicCollectionDetailView.as_view(),
        name="public_collection_detail",
    ),

    # Détail article public
    path("boutique/<slug:tenant_slug>/<int:item_pk>/", views.PublicItemDetailView.as_view(), name="public_detail"),

    # ------------------------------------------------------------------
    # DASHBOARD — Détail article
    # ------------------------------------------------------------------
    path("<int:pk>/", views.ItemDetailView.as_view(), name="item_detail"),

    # ------------------------------------------------------------------
    # Ventes prêt-à-porter
    # ------------------------------------------------------------------
    path("ventes/", views.SaleListView.as_view(), name="sale_list"),
    path("ventes/nouvelle/", views.SaleCreateView.as_view(), name="sale_create"),
    path("ventes/export/", views.SaleExportCSVView.as_view(), name="sale_export"),
    path("ventes/<int:pk>/", views.SaleDetailView.as_view(), name="sale_detail"),
    path("ventes/<int:pk>/recu/", views.SaleReceiptPDFView.as_view(), name="sale_receipt"),

    # ------------------------------------------------------------------
    # Stock
    # ------------------------------------------------------------------
    path("<int:pk>/stock/ajuster/", views.StockAdjustView.as_view(), name="stock_adjust"),
]