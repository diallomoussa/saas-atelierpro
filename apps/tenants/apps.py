"""Configuration de l'app tenants."""

from django.apps import AppConfig


class TenantsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.tenants"
    verbose_name = "Ateliers (tenants)"

    def ready(self) -> None:
        # Enregistre les signaux de l'app.
        import apps.tenants.signals  # noqa: F401