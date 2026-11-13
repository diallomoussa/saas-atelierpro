"""
Configuration PRODUCTION — Linux + Nginx + Gunicorn.

Sécurité forcée indépendamment du fichier .env :
  - DEBUG=False (impossible à surcharger par erreur)
  - HSTS 1 an + includeSubDomains + preload
  - Cookies sécurisés (Secure + HttpOnly)
  - SSL redirect + en-têtes de sécurité
  - CSP via middleware (skip si DEBUG)

Documentation : docs/security.md
"""

from .base import *  # noqa: F403, F401

# ------------------------------------------------------------------
# Debug — TOUJOURS False en production (indépendant du .env)
# ------------------------------------------------------------------
DEBUG = False

# ------------------------------------------------------------------
# Hôtes autorisés (surchargés par la variable d'environnement)
# ------------------------------------------------------------------
# ALLOWED_HOSTS reste celui défini dans base.py (lu depuis .env).
# En production, DJANGO_ALLOWED_HOSTS doit lister le(s) domaine(s) réel(s).

# ------------------------------------------------------------------
# HTTPS / HSTS
# ------------------------------------------------------------------
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 31_536_000  # 1 an
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# ------------------------------------------------------------------
# Cookies
# ------------------------------------------------------------------
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = True
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"

# ------------------------------------------------------------------
# En-têtes HTTP de sécurité
# ------------------------------------------------------------------
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"

# ------------------------------------------------------------------
# Fichiers statiques en production (Whitenoise)
# ------------------------------------------------------------------
# Le middleware Whitenoise est fourni par requirements/prod.txt.
# Il sert les fichiers statiques depuis STATIC_ROOT sans serveur web dédié.
MIDDLEWARE.insert(1, "whitenoise.middleware.WhiteNoiseMiddleware")  # noqa: F405
STATICFILES_STORAGE = "whitenoise.storage.CompressedManifestStaticFilesStorage"

# ------------------------------------------------------------------
# Journalisation production (fichier + console)
# ------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {name} {process:d} {message}",
            "style": "{",
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    "loggers": {
        "django.request": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
        "django.security": {
            "handlers": ["console"],
            "level": "WARNING",
            "propagate": False,
        },
    },
}

# ------------------------------------------------------------------
# Email en production — à configurer dans .env si activé
# ------------------------------------------------------------------
# EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
# EMAIL_HOST = env("EMAIL_HOST", default="")
# EMAIL_PORT = env.int("EMAIL_PORT", default=587)
# EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
# EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
# EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
# DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="noreply@atelierpro.app")