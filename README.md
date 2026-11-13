# AtelierPro

Plateforme SaaS de gestion complète d'ateliers de couture (Mali · Sénégal · Côte d'Ivoire).

## Statut

**Étape 1 terminée** — Environnement, squelette Django, connexion PostgreSQL.

## Prérequis

- Python 3.12+
- PostgreSQL 16
- Git
- Windows 11 (développement), Linux (production)

## Installation locale (développement)

```powershell
# 1. Cloner le dépôt (ou se placer dans le dossier du projet)
cd C:\Users\<VotreNom>\Documents\Dev\atelierpro

# 2. Créer et activer l'environnement virtuel
python -m venv venv
.\venv\Scripts\Activate.ps1

# 3. Installer les dépendances
python -m pip install --upgrade pip
python -m pip install -r requirements\dev.txt

# 4. Copier le modèle .env et le compléter
Copy-Item .env.example .env
# Éditer .env : renseigner DJANGO_SECRET_KEY et DATABASE_URL

# 5. Créer la base PostgreSQL (voir docs/installation.md)
# 6. Appliquer les migrations
python manage.py migrate

# 7. Lancer le serveur
python manage.py runserver