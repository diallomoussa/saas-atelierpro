"""Validateurs personnalisés."""

from __future__ import annotations

from django.core.exceptions import ValidationError


def validate_positive_amount(value) -> None:
    """Vérifie qu'un montant est positif ou nul."""
    if value is not None and value < 0:
        raise ValidationError("Le montant doit être positif ou nul.")


def validate_slug_lowercase(value: str) -> None:
    """Vérifie qu'un slug ne contient que des minuscules, chiffres et tirets."""
    import re

    if not re.fullmatch(r"[a-z0-9][a-z0-9\-]*", value):
        raise ValidationError(
            "Le slug doit contenir uniquement des minuscules, chiffres et tirets."
        )