"""URLs racine du projet AtelierPro."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.dashboard import views as dashboard_views

urlpatterns = [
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
    path("notifications/", include("apps.notifications.urls")),
    path("catalog/", include("apps.catalog.urls")),
    path("settings/", include("apps.tenants.urls")),
    path("saas-admin/", include("apps.saas_admin.urls")),
    path("", dashboard_views.root_view, name="home"),
]

if settings.DEBUG:
    try:
        import debug_toolbar  # noqa: F401

        urlpatterns = [
            path("__debug__/", include("debug_toolbar.urls")),
        ] + urlpatterns
    except ImportError:
        pass
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Handlers d'erreur personnalisés
handler403 = "django.views.defaults.permission_denied"
handler404 = "django.views.defaults.page_not_found"
handler500 = "django.views.defaults.server_error"