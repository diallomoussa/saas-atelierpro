"""Signaux de l'app tenants.

Auto-création des TenantSettings à la création d'un Tenant, afin que
chaque atelier dispose systématiquement de paramètres cohérents
(notamment pour les préfixes de référence et la devise).
"""

from __future__ import annotations

from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.tenants.models import Tenant, TenantSettings


@receiver(post_save, sender=Tenant)
def create_default_tenant_settings(sender, instance, created, **kwargs) -> None:
    """Crée les paramètres par défaut d'un atelier à sa création."""
    if created:
        TenantSettings.objects.get_or_create(tenant=instance)