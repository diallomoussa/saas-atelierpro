# AtelierPro

Plateforme SaaS de gestion complète d'ateliers de couture (Mali · Sénégal · Côte d'Ivoire).

![Version](https://img.shields.io/badge/version-1.0.0-brightgreen)
![Python](https://img.shields.io/badge/python-3.12+-blue)
![Django](https://img.shields.io/badge/django-5.2+-green)

## Statut

**Version 1.0.0 (MVP validé)** — Prêt pour la commercialisation.

- **255 tests automatisés verts**
- Architecture **multi-tenant** stricte
- Interface **premium** cohérente sur les 40+ écrans
- PDF professionnels (rapport, mesures, commande, reçu)
- Boutique publique par atelier
- Back-office éditeur (gestion ateliers, plans, abonnements)
- Sécurité durcie (HSTS, CSP, CSP Middleware, isolation RLS documentée)

## Modules métier

| Module | Fonctionnalités clés |
|---|---|
| **Clients** | Fiche complète, photo, coordonnées, historique |
| **Mesures** | Fiches versionnées, types de vêtements configurables, PDF |
| **Commandes** | Multi-articles, référence auto, statuts, bon de commande PDF |
| **Paiements** | Avances, soldes, reçus PDF, journal de caisse, dépenses |
| **Production** | Étapes configurables, assignation employés, suivi en temps réel |
| **Stocks** | Tissus, fils, accessoires, mouvements, alertes de seuil, fournisseurs |
| **Employés** | Fiches RH, photo, rémunération (mensuelle ou par complet), paiements |
| **Catalogue** | Articles prêt-à-porter, galerie d'images, vitrine publique |
| **Rapports** | CA, dépenses, bénéfices, exports PDF/Excel |
| **Notifications** | Alertes retards, stocks, soldes (centre de notifications) |

## Prérequis

- Python 3.12+
- PostgreSQL 16+
- Git
- WeasyPrint (dépendances GTK3)
- Windows 11 (dev) / Linux Ubuntu 22.04+ (prod)

## Installation rapide (dev)

```powershell
git clone <votre-repo-url> atelierpro
cd atelierpro
python -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements\dev.txt
Copy-Item .env.example .env
# Éditer .env : DJANGO_SECRET_KEY + DATABASE_URL
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver