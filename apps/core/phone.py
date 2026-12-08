"""Helpers de validation des numéros de téléphone.

Règles par pays UEMOA + Guinée pour les numéros mobiles.
Le validateur générique (8-15 chiffres) s'applique quand on ne connaît
pas le pays. Le validateur strict exige un préfixe mobile valide.
"""

from __future__ import annotations

import re

from django.core.exceptions import ValidationError


# Règles mobiles par pays (préfixes locaux + longueur locale attendue)
PHONE_RULES: dict[str, dict] = {
    "223": {  # Mali
        "name": "Mali",
        "mobile_prefixes": ("6", "7", "8", "9"),
        "local_length": 8,
        "example": "70 12 34 56",
    },
    "221": {  # Sénégal
        "name": "Sénégal",
        "mobile_prefixes": ("7",),
        "local_length": 9,
        "example": "77 123 45 67",
    },
    "225": {  # Côte d'Ivoire (nouveau plan 10 chiffres)
        "name": "Côte d'Ivoire",
        "mobile_prefixes": ("01", "05", "07"),
        "local_length": 10,
        "example": "07 12 34 56 78",
    },
    "226": {  # Burkina Faso
        "name": "Burkina Faso",
        "mobile_prefixes": ("5", "6", "7"),
        "local_length": 8,
        "example": "70 12 34 56",
    },
    "224": {  # Guinée
        "name": "Guinée",
        "mobile_prefixes": ("6",),
        "local_length": 9,
        "example": "622 12 34 56",
    },
    "228": {  # Togo
        "name": "Togo",
        "mobile_prefixes": ("7", "9"),
        "local_length": 8,
        "example": "90 12 34 56",
    },
    "227": {  # Niger
        "name": "Niger",
        "mobile_prefixes": ("8", "9"),
        "local_length": 8,
        "example": "90 12 34 56",
    },
    "229": {  # Bénin (accepte ancien 8ch et nouveau 10ch)
        "name": "Bénin",
        "mobile_prefixes": ("9", "6", "01"),
        "local_length": None,  # 8 ou 10
        "example": "97 12 34 56",
    },
}


def normalize_phone_digits(value: str | None) -> str:
    """Retourne le numéro nettoyé (chiffres uniquement, sans + ni 00)."""
    if not value:
        return ""
    digits = re.sub(r"\D", "", str(value))
    if digits.startswith("00"):
        digits = digits[2:]
    return digits


def validate_phone_number(value: str | None, country_code: str | None = None) -> str:
    """Valide un numéro de téléphone et retourne sa forme normalisée.

    Args:
        value: numéro brut (ex. "+223 70 12 34 56")
        country_code: indicatif pays attendu (ex. "223"). Si None, validation
            générique (8-15 chiffres).

    Returns:
        Le numéro normalisé (chiffres uniquement, avec indicatif si applicable).

    Raises:
        ValidationError avec message clair en cas de numéro invalide.
    """
    if not value or not str(value).strip():
        return ""  # vide autorisé (le caractère obligatoire est géré par le formulaire)

    digits = normalize_phone_digits(value)

    if not digits:
        raise ValidationError("Le numéro ne doit contenir que des chiffres.")

    # Validation générique E.164
    if len(digits) < 8:
        raise ValidationError(
            "Le numéro est trop court (8 chiffres minimum après l'indicatif)."
        )
    if len(digits) > 15:
        raise ValidationError(
            "Le numéro est trop long (15 chiffres maximum)."
        )

    # Validation stricte par pays si demandée
    if country_code and country_code in PHONE_RULES:
        rules = PHONE_RULES[country_code]
        local = digits
        if digits.startswith(country_code):
            local = digits[len(country_code):]

        # Longueur locale
        expected = rules["local_length"]
        if expected is not None and len(local) != expected:
            raise ValidationError(
                f"Un numéro {rules['name']} doit contenir {expected} chiffres "
                f"après l'indicatif (+{country_code}). "
                f"Exemple : +{country_code} {rules['example']}."
            )

        # Préfixe mobile
        if not any(local.startswith(p) for p in rules["mobile_prefixes"]):
            prefixes = " ou ".join(rules["mobile_prefixes"])
            raise ValidationError(
                f"Un numéro mobile {rules['name']} doit commencer par {prefixes}. "
                f"Exemple : +{country_code} {rules['example']}."
            )

    return digits