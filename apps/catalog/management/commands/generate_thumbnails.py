"""Commande : génère les thumbnails pour les images existantes."""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.catalog.models import ReadyToWearImage, ReadyToWearItem
from apps.catalog.utils import generate_thumbnails


class Command(BaseCommand):
    help = "Génère les thumbnails WebP pour toutes les images produits existantes."

    def handle(self, *args, **options):
        total = 0
        errors = 0

        # 1) Images principales (ReadyToWearItem.image)
        for item in ReadyToWearItem.all_objects.exclude(image="").iterator():
            if item.image:
                result = generate_thumbnails(item.image)
                if result:
                    total += 1
                else:
                    errors += 1
                    self.stderr.write(
                        self.style.WARNING(f"Échec : {item.image.name}")
                    )

        # 2) Images de galerie (ReadyToWearImage.image)
        for img in ReadyToWearImage.all_objects.iterator():
            if img.image:
                result = generate_thumbnails(img.image)
                if result:
                    total += 1
                else:
                    errors += 1
                    self.stderr.write(
                        self.style.WARNING(f"Échec : {img.image.name}")
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"Terminé : {total} images traitées, {errors} erreurs."
            )
        )