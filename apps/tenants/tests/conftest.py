"""Fixtures partagées pour les tests de l'app tenants.

Le seed des formules (migration de données `0003_seed_default_plans`)
s'exécute lors de la création de la DB de test, ce qui introduit des
formules par défaut dans la table. Plusieurs tests de l'app créent leurs
propres formules avec des noms identiques (ex. "Essentiel", "Pro",
"Premium") et entreraient en collision avec les formules seedées.

Cette fixture autouse garantit que chaque test de l'app tenants démarre
avec une table Plan vide, préservant l'intention originale des tests.
"""

from __future__ import annotations

import pytest

from apps.tenants.models import Plan


@pytest.fixture(autouse=True)
def clean_plans(db):
    """Vide la table Plan avant chaque test de l'app tenants."""
    Plan.objects.all().delete()
    yield