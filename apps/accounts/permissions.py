"""Constantes de rôles et helpers de permissions.

Les rôles définis ici sont la référence métier. Ils sont alignés sur
User.Role (dans models.py) mais exposés séparément pour être utilisés
dans les décorateurs, mixins et templates sans importer les modèles.
"""

from __future__ import annotations

# Constantes de rôles (doivent rester synchronisées avec User.Role)
ROLE_OWNER = "owner"
ROLE_MANAGER = "manager"
ROLE_COUTURIER = "couturier"
ROLE_CAISSIER = "caissier"
ROLE_READONLY = "readonly"
ROLE_SAAS_ADMIN = "saas_admin"

# Rôles ayant accès à la gestion complète d'un atelier
ROLES_TENANT_ADMIN = (ROLE_OWNER, ROLE_MANAGER)

# Rôles ayant accès aux finances
ROLES_FINANCE = (ROLE_OWNER, ROLE_MANAGER, ROLE_CAISSIER)

# Rôles pouvant consulter (au minimum)
ROLES_READ = (
    ROLE_OWNER,
    ROLE_MANAGER,
    ROLE_COUTURIER,
    ROLE_CAISSIER,
    ROLE_READONLY,
)

# Libellés pour les templates
ROLE_LABELS = {
    ROLE_OWNER: "Propriétaire",
    ROLE_MANAGER: "Manager",
    ROLE_COUTURIER: "Couturier",
    ROLE_CAISSIER: "Caissier",
    ROLE_READONLY: "Lecture seule",
    ROLE_SAAS_ADMIN: "Administrateur SaaS",
}