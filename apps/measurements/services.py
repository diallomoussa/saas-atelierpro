"""Services métier de l'app measurements."""

from __future__ import annotations

from apps.measurements.models import GarmentType, Measurement


DEFAULT_GARMENT_TYPES = [
    {
        "name": "Chemise",
        "order": 1,
        "fields_schema": [
            {"key": "tour_cou", "label": "Tour de cou", "unit": "cm"},
            {"key": "poitrine", "label": "Poitrine", "unit": "cm"},
            {"key": "taille", "label": "Taille", "unit": "cm"},
            {"key": "longueur_manche", "label": "Longueur manche", "unit": "cm"},
            {"key": "longueur_totale", "label": "Longueur totale", "unit": "cm"},
        ],
    },
    {
        "name": "Pantalon",
        "order": 2,
        "fields_schema": [
            {"key": "taille", "label": "Taille", "unit": "cm"},
            {"key": "hanches", "label": "Hanches", "unit": "cm"},
            {"key": "longueur_totale", "label": "Longueur totale", "unit": "cm"},
            {"key": "longueur_cuisse", "label": "Longueur cuisse", "unit": "cm"},
            {"key": "bas", "label": "Tour de bas", "unit": "cm"},
        ],
    },
    {
        "name": "Robe",
        "order": 3,
        "fields_schema": [
            {"key": "poitrine", "label": "Poitrine", "unit": "cm"},
            {"key": "taille", "label": "Taille", "unit": "cm"},
            {"key": "hanches", "label": "Hanches", "unit": "cm"},
            {"key": "longueur_totale", "label": "Longueur totale", "unit": "cm"},
        ],
    },
    {
        "name": "Boubou",
        "order": 4,
        "fields_schema": [
            {"key": "tour_tete", "label": "Tour de tête", "unit": "cm"},
            {"key": "envergure", "label": "Envergure", "unit": "cm"},
            {"key": "longueur_totale", "label": "Longueur totale", "unit": "cm"},
        ],
    },
]


def ensure_default_garment_types(tenant) -> None:
    """Crée les types standards pour un tenant qui n'en a aucun.

    Idempotent : si le tenant possède déjà au moins un GarmentType,
    la fonction ne fait rien.
    """
    if GarmentType.all_objects.filter(tenant=tenant).exists():
        return
    for data in DEFAULT_GARMENT_TYPES:
        GarmentType.all_objects.create(tenant=tenant, **data)


def next_measurement_version(client, garment_type) -> int:
    """Retourne le numéro de version à utiliser pour une nouvelle prise."""
    last = (
        Measurement.all_objects.filter(client=client, garment_type=garment_type)
        .order_by("-version")
        .first()
    )
    return (last.version + 1) if last else 1