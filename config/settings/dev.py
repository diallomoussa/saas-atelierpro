"""Configuration pour l'environnement de DÉVELOPPEMENT (Windows 11 local)."""

from __future__ import annotations

# ⚠️ TOUJOURS en premier : charge les settings de base et INSTALLED_APPS
from .base import *  # noqa: F403, F401

# ------------------------------------------------------------------
# Debug
# ------------------------------------------------------------------
DEBUG = True
ALLOWED_HOSTS = ["127.0.0.1", "localhost"]

# ------------------------------------------------------------------
# Applications de développement
# ------------------------------------------------------------------
INSTALLED_APPS += ["debug_toolbar"]  # noqa: F405

MIDDLEWARE.insert(0, "debug_toolbar.middleware.DebugToolbarMiddleware")  # noqa: F405

INTERNAL_IPS = ["127.0.0.1", "::1"]

# ------------------------------------------------------------------
# Debug toolbar : ne PAS afficher en test ni quand DEBUG=False
# ------------------------------------------------------------------
def _show_toolbar(request):
    """Affiche la toolbar uniquement en dev réel (DEBUG=True), jamais en test."""
    import os
    # pytest-django positionne systématiquement cette variable
    if os.environ.get("PYTEST_CURRENT_TEST") or os.environ.get("PYTEST_VERSION"):
        return False
    if not DEBUG:
        return False
    if "/test-" in request.path:
        return False
    return True


DEBUG_TOOLBAR_CONFIG = {
    "SHOW_TOOLBAR_CALLBACK": _show_toolbar,
}

# ------------------------------------------------------------------
# Courriel : affichage console en dev (pas d'envoi réel)
# ------------------------------------------------------------------
EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"

# ------------------------------------------------------------------
# Journalisation plus verbeuse
# ------------------------------------------------------------------
LOGGING["root"]["level"] = "DEBUG"  # noqa: F405

# ------------------------------------------------------------------
# Sécurité (assouplie en dev)
# ------------------------------------------------------------------
CSRF_COOKIE_SECURE = False
SESSION_COOKIE_SECURE = False
# En développement : ne pas bloquer les ateliers expirés.
# Le middleware SubscriptionMiddleware est ignoré.
SUBSCRIPTION_ENFORCEMENT_ENABLED = False