"""Utilitaires partagés (formatage, normalisation)."""

from __future__ import annotations

import re


def normalize_phone(raw: str | None) -> str:
    """Normalise un numéro de téléphone (chiffres uniquement).

    La validation pays-spécifique sera ajoutée à l'Étape 7.
    """
    if not raw:
        return ""
    return re.sub(r"\D", "", str(raw))


def format_money_xof(amount) -> str:
    """Formate un montant en XOF : « 1 234 567 FCFA »."""
    if amount is None:
        return "—"
    try:
        value = int(amount)
    except (TypeError, ValueError):
        return str(amount)
    sign = "-" if value < 0 else ""
    formatted = f"{abs(value):,}".replace(",", "\u202f")  # espace fine insécable
    return f"{sign}{formatted} FCFA"