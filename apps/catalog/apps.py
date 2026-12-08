"""Configuration de l'app catalog."""

from django.apps import AppConfig


class CatalogConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.catalog"
    verbose_name = "Catalogue prêt-à-porter"

    def ready(self) -> None:
        # Enregistrer les signaux (génération automatique des thumbnails)
        import apps.catalog.signals  # noqa: F401