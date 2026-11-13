"""
URLs racine du projet AtelierPro.
À l'Étape 1 : uniquement /admin/ et la page d'accueil minimale.
Les URLs métier seront ajoutées aux étapes 2+.
"""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

urlpatterns = [
    path("admin/", admin.site.urls),
    path(
        "",
        TemplateView.as_view(template_name="home.html"),
        name="home",
    ),
]

# Debug toolbar (uniquement en dev)
from django.conf import settings  # noqa: E402

if settings.DEBUG:
    try:
        import debug_toolbar  # noqa: F401

        urlpatterns = [
            path("__debug__/", include("debug_toolbar.urls")),
        ] + urlpatterns
    except ImportError:
        pass