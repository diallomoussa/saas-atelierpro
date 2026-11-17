# AtelierPro

Plateforme SaaS de gestion complète d'ateliers de couture (Mali · Sénégal · Côte d'Ivoire).

## Statut du projet

**Version 1.0.0 (MVP validé)** — Prêt pour la commercialisation.

## Prérequis locaux (développement)

- Python 3.12+
- PostgreSQL 16+
- Git
- WeasyPrint & GTK3 (pour la génération de PDF)
- Windows 11 (ou Linux/Mac)

## Installation locale (Windows 11)

```powershell
# 1. Cloner le dépôt
git clone <votre-repo-url> atelierpro
cd atelierpro

# 2. Créer et activer l'environnement virtuel
python -m venv venv
.\venv\Scripts\Activate.ps1

# 3. Installer les dépendances
python -m pip install --upgrade pip
python -m pip install -r requirements\dev.txt

# 4. Copier le modèle .env et le compléter
Copy-Item .env.example .env
# Éditer .env : renseigner DJANGO_SECRET_KEY et DATABASE_URL

# 5. Créer la base PostgreSQL
# psql -U postgres
# CREATE USER atelierpro_user WITH PASSWORD '...';
# CREATE DATABASE atelierpro_dev OWNER atelierpro_user;
# GRANT ALL PRIVILEGES ON DATABASE atelierpro_dev TO atelierpro_user;

# 6. Appliquer les migrations
python manage.py migrate

# 7. Lancer le serveur
python manage.py runserver