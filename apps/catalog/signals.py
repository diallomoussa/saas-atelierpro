"""Signaux pour la génération automatique des thumbnails."""

from __future__ import annotations

from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.catalog.models import ReadyToWearImage
from apps.catalog.utils import generate_thumbnails


@receiver(post_save, sender=ReadyToWearImage)
def generate_thumbnails_on_save(sender, instance, **kwargs):
    """Génère les thumbnails à chaque création d'une ReadyToWearImage.

    Note : les thumbnails sont aussi générés pour l'image principale
    (`ReadyToWearItem.image`) — voir la vue d'édition du produit qui
    appelle `generate_thumbnails()` directement.
    """
    if instance.image:
        generate_thumbnails(instance.image)