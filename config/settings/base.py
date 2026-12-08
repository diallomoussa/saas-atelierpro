"""
Configuration de base commune à tous les environnements.

Ce fichier ne doit PAS être exécuté directement : il est importé par
dev.py (développement) et prod.py (production).
"""

from pathlib import Path

import environ

# ------------------------------------------------------------------
# Chemins
# ------------------------------------------------------------------
# BASE_DIR pointe vers la racine du projet (dossier contenant manage.py)
# base.py est dans config/settings/, donc on remonte de 3 niveaux.
BASE_DIR = Path(__file__).resolve().parent.parent.parent

# ------------------------------------------------------------------
# Lecture des variables d'environnement
# ------------------------------------------------------------------
env = environ.Env(
    DJANGO_DEBUG=(bool, False),
    DJANGO_ALLOWED_HOSTS=(list, []),
    DJANGO_CSRF_TRUSTED_ORIGINS=(list, []),
    DJANGO_LANGUAGE_CODE=(str, "fr-fr"),
    DJANGO_TIME_ZONE=(str, "Africa/Bamako"),
    DJANGO_SECURE_SSL_REDIRECT=(bool, False),
    DJANGO_SECURE_HSTS_SECONDS=(int, 0),
    DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS=(bool, False),
    DJANGO_SECURE_HSTS_PRELOAD=(bool, False),
    DJANGO_SESSION_COOKIE_SECURE=(bool, False),
    DJANGO_CSRF_COOKIE_SECURE=(bool, False),
)

# Charge le fichier .env à la racine du projet
env.read_env(BASE_DIR / ".env")

# ------------------------------------------------------------------
# Sécurité de base
# ------------------------------------------------------------------
SECRET_KEY = env("DJANGO_SECRET_KEY")
DEBUG = env("DJANGO_DEBUG")
ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS")
CSRF_TRUSTED_ORIGINS = env("DJANGO_CSRF_TRUSTED_ORIGINS")

# ------------------------------------------------------------------
# Applications
# ------------------------------------------------------------------
DJANGO_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
]

THIRD_PARTY_APPS = [
    # Les apps tierces seront ajoutées ici au fil des étapes
]

LOCAL_APPS = [
    "apps.core",
    "apps.tenants",
    "apps.accounts",
    "apps.dashboard",
    "apps.clients",
    "apps.measurements",
    "apps.orders",
    "apps.payments",
    "apps.production",
    "apps.employees",
    "apps.inventory",
    "apps.notifications",
    "apps.saas_admin",
    "apps.catalog",
]

INSTALLED_APPS = DJANGO_APPS + THIRD_PARTY_APPS + LOCAL_APPS

# ------------------------------------------------------------------
# Middleware
# ------------------------------------------------------------------
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.core.middleware.TenantMiddleware",
    "apps.core.middleware.SubscriptionMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.core.middleware.ContentSecurityPolicyMiddleware",
]

# ------------------------------------------------------------------
# URLs et WSGI/ASGI
# ------------------------------------------------------------------
ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# ------------------------------------------------------------------
# Templates
# ------------------------------------------------------------------
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates", BASE_DIR / "templates" / "errors"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
            "django.template.context_processors.debug",
            "django.template.context_processors.request",
            "django.contrib.auth.context_processors.auth",
            "django.contrib.messages.context_processors.messages",
            "apps.core.context_processors.tenant",
        ],
        },
    },
]

# ------------------------------------------------------------------
# Base de données
# ------------------------------------------------------------------
# Utilise la variable d'environnement DATABASE_URL.
# Format : postgresql://user:password@host:port/dbname
DATABASES = {
    "default": env.db("DATABASE_URL"),
}

# ------------------------------------------------------------------
# Validation des mots de passe
# ------------------------------------------------------------------
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ------------------------------------------------------------------
# Internationalisation
# ------------------------------------------------------------------
LANGUAGE_CODE = env("DJANGO_LANGUAGE_CODE")
TIME_ZONE = env("DJANGO_TIME_ZONE")
USE_I18N = True
USE_TZ = True

LOCALE_PATHS = [BASE_DIR / "locale"]

# ------------------------------------------------------------------
# Fichiers statiques et médias
# ------------------------------------------------------------------
STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

# ------------------------------------------------------------------
# Divers
# ------------------------------------------------------------------
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ------------------------------------------------------------------
# Journalisation de base (surchargée en prod.py)
# ------------------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "{levelname} {asctime} {name} {message}",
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
}

# ------------------------------------------------------------------
# Authentification
# ------------------------------------------------------------------
# Modèle User personnalisé (défini dans apps.accounts)
AUTH_USER_MODEL = "accounts.User"

# URLs de redirection
LOGIN_URL = "/accounts/login/"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/accounts/login/"

# ------------------------------------------------------------------
# Abonnement — enforcement
# ------------------------------------------------------------------
# Active/désactive le blocage des ateliers dont l'essai a expiré
# ou dont l'abonnement n'est plus valide.
# En dev, cette option est désactivée dans dev.py pour ne pas bloquer
# le développement et les tests automatisés.
SUBSCRIPTION_ENFORCEMENT_ENABLED = env.bool(
    "SUBSCRIPTION_ENFORCEMENT_ENABLED", default=True
)

# ------------------------------------------------------------------
# Support éditeur — coordonnées affichées sur la page "abonnement expiré"
# ------------------------------------------------------------------
ATELIERPRO_SUPPORT_PHONE = env(
    "ATELIERPRO_SUPPORT_PHONE", default="+223 74 50 87 73"
)
ATELIERPRO_SUPPORT_WHATSAPP = env(
    "ATELIERPRO_SUPPORT_WHATSAPP", default="+223 74 50 87 73"
)
ATELIERPRO_SUPPORT_EMAIL = env(
    "ATELIERPRO_SUPPORT_EMAIL", default="support@atelierpro.app"
)