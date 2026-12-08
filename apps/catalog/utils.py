"""Utilitaires de génération de thumbnails et srcset."""

from __future__ import annotations

import io
import os
from pathlib import Path

from django.core.files.base import ContentFile
from PIL import Image


THUMB_SIZES = {
    "thumb": 200,   # Petites vignettes (grilles mobiles)
    "medium": 400,  # Grilles tablette
    "large": 800,   # Grands écrans
}


def generate_thumbnails(image_field) -> dict[str, str]:
    """Génère 3 thumbnails WebP à côté de l'image originale.

    Retourne un dict {size_name: relative_path} des fichiers générés.
    Si l'image est absente ou non lisible, retourne {}.

    Idempotent : si les thumbnails existent déjà, ne les régénère pas.
    """
    if not image_field or not image_field.name:
        return {}

    original_path = image_field.path
    if not os.path.exists(original_path):
        return {}

    base_dir = os.path.dirname(original_path)
    base_name = os.path.splitext(os.path.basename(original_path))[0]
    results = {}

    try:
        with Image.open(original_path) as img:
            # Convertir en RGB (WebP ne supporte pas tous les modes)
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")

            for size_name, max_size in THUMB_SIZES.items():
                thumb_filename = f"{base_name}_{size_name}.webp"
                thumb_path = os.path.join(base_dir, thumb_filename)

                # Skip si déjà généré
                if os.path.exists(thumb_path):
                    results[size_name] = _relative_url(image_field, thumb_filename)
                    continue

                # Redimensionner en conservant le ratio (pas d'upscale)
                thumb_img = img.copy()
                thumb_img.thumbnail((max_size, max_size), Image.LANCZOS)

                # Sauvegarder en WebP (qualité 82 = bon compromis)
                buffer = io.BytesIO()
                thumb_img.save(buffer, format="WEBP", quality=82, method=6)
                buffer.seek(0)

                # Écrire directement sur le disque
                with open(thumb_path, "wb") as f:
                    f.write(buffer.read())

                results[size_name] = _relative_url(image_field, thumb_filename)

    except Exception:
        # Si Pillow échoue (image corrompue), on ne casse rien
        return {}

    return results


def _relative_url(image_field, filename: str) -> str:
    """Construit l'URL relative d'un thumbnail à côté de l'image originale."""
    original_name = image_field.name  # ex: "catalog/items/2026/12/robe.jpg"
    base_dir = os.path.dirname(original_name)  # ex: "catalog/items/2026/12"
    return f"{base_dir}/{filename}"


def get_srcset(image_field) -> str:
    """Retourne la valeur `srcset` HTML pour une image produit.

    Ex: "…/robe_thumb.webp 200w, …/robe_medium.webp 400w, …/robe_large.webp 800w"
    Si aucun thumbnail n'existe, retourne "".
    """
    if not image_field or not image_field.name:
        return ""

    from django.conf import settings

    base_url = settings.MEDIA_URL.rstrip("/")
    base_dir = os.path.dirname(image_field.name)
    base_name = os.path.splitext(os.path.basename(image_field.name))[0]

    parts = []
    for size_name, max_size in THUMB_SIZES.items():
        thumb_path = Path(settings.MEDIA_ROOT) / base_dir / f"{base_name}_{size_name}.webp"
        if thumb_path.exists():
            url = f"{base_url}/{base_dir}/{base_name}_{size_name}.webp"
            parts.append(f"{url} {max_size}w")

    return ", ".join(parts)