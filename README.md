# AtelierPro

Plateforme SaaS multi-tenant de gestion d'ateliers de couture (Mali, Sénégal, Côte d'Ivoire).

## Fonctionnalités

Clients, mesures, commandes sur mesure, prêt-à-porter (vitrine publique), production, paiements, dépenses, stocks, employés, notifications, dashboard, rapports PDF/Excel, back-office éditeur.

## Stack

Python 3.13 · Django 5.2 · PostgreSQL 16 · psycopg 3.2 · WeasyPrint 70 · openpyxl 3.1 · Pillow 13 · Bootstrap 5.3 (vendorisé, **aucun CDN**) · Chart.js 4.4 · pytest 9.2.

Tests : `pytest -q` → **464 passed, 0 échec**.

## Architecture

Monolithe Django modulaire, une app par domaine (`apps/core`, `apps/tenants`, `apps/accounts`, `apps/catalog`, etc.).

Multi-tenant par schéma partagé + `tenant_id`. `TenantManager` filtre auto ; `AllTenantManager` (`Model.all_objects`) réservé services internes/tests/admin. Contextvar via `TenantMiddleware`, blocage abonnement via `SubscriptionMiddleware`.

Détail complet : `docs/architecture.md`.

## Installation

~~~bash
python -m venv venv
# Windows : venv\Scripts\activate  |  Linux : source venv/bin/activate
pip install -r requirements/dev.txt
cp .env.example .env    # éditer DATABASE_URL, DJANGO_SECRET_KEY
python manage.py migrate
python manage.py runserver