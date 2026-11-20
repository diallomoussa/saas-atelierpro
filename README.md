# AtelierPro

Plateforme SaaS de gestion complète d'ateliers de couture (Mali · Sénégal · Côte d'Ivoire).

## 🎉 Version 1.0.0 — Prête pour la commercialisation

AtelierPro est un SaaS multi-tenant professionnel conçu pour les ateliers de couture d'Afrique de l'Ouest. Interface premium, sécurité renforcée, isolation stricte des données.

## Fonctionnalités

- **Gestion clients** : fiches complètes, historique, recherche, filtres
- **Mesures** : fiches versionnées, types de vêtements configurables, PDF professionnel
- **Commandes** : références auto, multi-articles, statuts, priorités
- **Production** : étapes configurables, assignation employés, suivi temps réel
- **Paiements** : partiels, soldes, journal de caisse, reçus PDF
- **Stocks** : matières premières, mouvements, alertes seuil
- **Employés** : rémunération mensuelle ou par complet, assignation tâches
- **Rapports** : CA, dépenses, bénéfices, exports PDF et Excel
- **Notifications** : alertes internes automatiques
- **Console SaaS** : gestion multi-ateliers, plans tarifaires, abonnements, journal d'audit

## Stack technique

- **Backend** : Python 3.12+, Django 5.2, PostgreSQL 16
- **Frontend** : HTML5, CSS3, Bootstrap 5.3, JavaScript vanilla, Chart.js
- **PDF** : WeasyPrint
- **Tests** : pytest, pytest-django (230+ tests)
- **Sécurité** : multi-tenant strict, HSTS, CSP, cookies sécurisés, RLS PostgreSQL optionnelle

## Installation locale (Windows 11)

```powershell
git clone <repo-url> atelierpro
cd atelierpro
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements\dev.txt
Copy-Item .env.example .env
# Éditer .env : DJANGO_SECRET_KEY + DATABASE_URL
python manage.py migrate
python manage.py runserver