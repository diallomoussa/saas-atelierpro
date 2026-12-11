"""URLs racine du projet AtelierPro."""
from django.contrib.sitemaps.views import sitemap

from apps.catalog.sitemaps import CollectionSitemap, ProductSitemap, TenantHomeSitemap
from apps.tenants.views import robots_txt
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.dashboard import views as dashboard_views
from apps.orders.views import public_order_tracking
from apps.tenants.views import SubscriptionExpiredView  # ✅ import propre

# ------------------------------------------------------------------
# 1. URLS DE LA DEBUG TOOLBAR EN PREMIER (indispensable si DEBUG=True)
# ------------------------------------------------------------------
urlpatterns = []

if settings.DEBUG:
    try:
        import debug_toolbar  # noqa: F401
        urlpatterns = [
            path("__debug__/", include("debug_toolbar.urls")),
        ]
    except ImportError:
        pass
SITEMAPS = {
    "products": ProductSitemap,
    "collections": CollectionSitemap,
    "tenants": TenantHomeSitemap,
}
# ------------------------------------------------------------------
# 2. URLS DE L'APPLICATION
# ------------------------------------------------------------------
urlpatterns += [
    path("admin/", admin.site.urls),
    path("accounts/", include("apps.accounts.urls")),
    path("dashboard/", include("apps.dashboard.urls")),
    path("clients/", include("apps.clients.urls")),
    path("measurements/", include("apps.measurements.urls")),
    path("orders/", include("apps.orders.urls")),
    path("payments/", include("apps.payments.urls")),
    path("production/", include("apps.production.urls")),
    path("employees/", include("apps.employees.urls")),
    path("inventory/", include("apps.inventory.urls")),
    path("catalog/", include("apps.catalog.urls")),
    path("notifications/", include("apps.notifications.urls")),
    path("settings/", include("apps.tenants.urls")),
    path("saas-admin/", include("apps.saas_admin.urls")),

    # ✅ Abonnement expiré — juste avant la racine
    path(
        "subscription-expired/",
        SubscriptionExpiredView.as_view(),
        name="subscription_expired",
    ),

    # Sitemap XML
    path("sitemap.xml", sitemap, {"sitemaps": SITEMAPS}, name="sitemap"),
    path("robots.txt", robots_txt, name="robots_txt"),

    # Suivi public de commande (sans authentification, token UUID)
    path(
        "suivi/<uuid:token>/",
        public_order_tracking,
        name="public_order_tracking",
    ),

    path("", dashboard_views.root_view, name="home"),
]

# ------------------------------------------------------------------
# 3. ROUTES DE TEST POUR LES PAGES D'ERREUR (DEBUG uniquement)
# ------------------------------------------------------------------
if settings.DEBUG:
    from django.views.generic import TemplateView

    urlpatterns += [
        path("test-404/", TemplateView.as_view(template_name="errors/404.html"), name="test_404"),
        path("test-403/", TemplateView.as_view(template_name="errors/403.html"), name="test_403"),
        path("test-500/", TemplateView.as_view(template_name="errors/500.html"), name="test_500"),
    ]

# ------------------------------------------------------------------
# 4. FICHIERS MÉDIAS EN DERNIER (DEBUG uniquement)
# ------------------------------------------------------------------
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Handlers d'erreur personnalisés (404, 403, 500)
handler403 = "django.views.defaults.permission_denied"
handler404 = "django.views.defaults.page_not_found"
handler500 = "django.views.defaults.server_error"

# Alternative pour utiliser nos templates templates/errors/*.html :
# (Django les trouve automatiquement s'ils sont nommés 403.html, 404.html, 500.html
#  dans un dossier "templates" — c'est déjà le cas ici.)