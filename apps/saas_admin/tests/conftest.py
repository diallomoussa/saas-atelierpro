"""Fixtures partagées pour les tests de l'app saas_admin.

Le seed des formules (migration `tenants.0003_seed_default_plans`)
insère Essentiel / Pro / Premium dans la base de test. Les fixtures de
l'app saas_admin créent leurs propres plans et entreraient en collision
sur la contrainte unique de `name`.

Cette fixture autouse garantit que chaque test de l'app saas_admin
démarre avec une table Plan vide, préservant l'intention originale
des tests qui créent leurs propres plans.
"""

from __future__ import annotations

import pytest

from apps.tenants.models import Plan


@pytest.fixture(autouse=True)
def clean_plans(db):
    """Vide la table Plan avant chaque test de l'app saas_admin."""
    Plan.objects.all().delete()
    yield