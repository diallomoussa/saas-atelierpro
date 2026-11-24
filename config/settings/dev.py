"""
Configuration pour l'environnement de DÉVELOPPEMENT (Windows 11 local).
"""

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

# Désactiver la debug toolbar sur les routes de test d'erreur
DEBUG_TOOLBAR_CONFIG = {
    "SHOW_TOOLBAR_CALLBACK": lambda request: "/test-" not in request.path,
}