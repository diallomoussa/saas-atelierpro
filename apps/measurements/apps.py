"""Configuration de l'app measurements."""

from django.apps import AppConfig


class MeasurementsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.measurements"
    verbose_name = "Mesures"