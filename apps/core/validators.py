"""Validateurs personnalisés."""

from __future__ import annotations

import re

from django.core.exceptions import ValidationError


def validate_positive_amount(value) -> None:
    """Vérifie qu'un montant est positif ou nul."""
    if value is not None and value < 0:
        raise ValidationError("Le montant doit être positif ou nul.")


def validate_slug_lowercase(value: str) -> None:
    """Vérifie qu'un slug ne contient que des minuscules, chiffres et tirets."""
    if not re.fullmatch(r"[a-z0-9][a-z0-9\-]*", value):
        raise ValidationError(
            "Le slug doit contenir uniquement des minuscules, chiffres et tirets."
        )


def validate_logo_size(value) -> None:
    """Vérifie la taille d'un fichier (logo, image) — 2 Mo maximum."""
    if value and hasattr(value, "size") and value.size > 2 * 1024 * 1024:
        raise ValidationError("Le fichier ne doit pas dépasser 2 Mo.")