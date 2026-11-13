#!/usr/bin/env python
"""Utilitaire de ligne de commande Django pour les tâches administratives."""

import os
import sys


def main() -> None:
    """Point d'entrée principal."""
    # En développement, utilise config.settings.dev.
    # En production, définir la variable DJANGO_SETTINGS_MODULE=config.settings.prod
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.dev")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Impossible d'importer Django. Assurez-vous qu'il est installé "
            "et que l'environnement virtuel est activé."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()