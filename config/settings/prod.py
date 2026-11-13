"""
Configuration pour l'environnement de PRODUCTION (Linux + Nginx + Gunicorn).
Cette configuration sera complétée à l'Étape 17 (durcissement sécurité)
et à l'Étape 18 (déploiement).
"""

from .base import *  # noqa: F403, F401

# ------------------------------------------------------------------
# Debug
# ------------------------------------------------------------------
DEBUG = False

# ------------------------------------------------------------------
# Sécurité HTTP (durcissement progressif)
# ------------------------------------------------------------------
SECURE_SSL_REDIRECT = env("DJANGO_SECURE_SSL_REDIRECT")  # noqa: F405
SECURE_HSTS_SECONDS = env("DJANGO_SECURE_HSTS_SECONDS")  # noqa: F405
SECURE_HSTS_INCLUDE_SUBDOMAINS = env("DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS")  # noqa: F405
SECURE_HSTS_PRELOAD = env("DJANGO_SECURE_HSTS_PRELOAD")  # noqa: F405
SESSION_COOKIE_SECURE = env("DJANGO_SESSION_COOKIE_SECURE")  # noqa: F405
CSRF_COOKIE_SECURE = env("DJANGO_CSRF_COOKIE_SECURE")  # noqa: F405
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = "DENY"