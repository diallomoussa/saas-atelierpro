# AtelierPro

**Plateforme SaaS de gestion d'ateliers de couture — Mali · Sénégal · Côte d'Ivoire**

AtelierPro est un logiciel de gestion complet, multi-tenant, destiné aux ateliers de couture indépendants en Afrique de l'Ouest. Il couvre l'ensemble du cycle métier : clients, mesures, commandes sur mesure, prêt-à-porter (catalogue + vitrine publique), production, paiements, dépenses, stocks, employés, notifications, tableau de bord, rapports et back-office éditeur.

> **Nom provisoire** — « AtelierPro » validé à la Phase 1 et conservé depuis. Une mention isolée de « Aucune Friction » reste à trancher avec le porteur du projet.

## Sommaire

- [Fonctionnalités](#fonctionnalités)
- [Stack technique](#stack-technique)
- [Architecture](#architecture)
- [Installation (développement)](#installation-développement)
- [Tests](#tests)
- [Déploiement](#déploiement)
- [Documentation](#documentation)
- [Statut du projet](#statut-du-projet)
- [Devise et marchés ciblés](#devise-et-marchés-ciblés)

## Fonctionnalités

- **Clients et mesures** : fiche client, historique, mesures versionnées par type de vêtement.
- **Commandes sur mesure** : lignes, avances, solde, statuts, priorité, échéances.
- **Paiements et dépenses** : journal de caisse, méthodes (espèces, Mobile Money enregistré manuellement), catégories.
- **Production** : étapes paramétrables, progression par commande, affectation couturier / employé.
- **Stocks** : articles, fournisseurs, mouvements (entrée / sortie / ajustement), lien automatique entrée de stock ↔ dépense (tissus).
- **Prêt-à-porter** : catalogue produits, sous-catégories, marques, collections automatiques ou manuelles, vitrine publique (SEO, JSON-LD, sitemap, favoris, quick view).
- **Employés** : fiches, fonctions, salaires, rattachement optionnel à un compte utilisateur.
- **Tableau de bord** : KPI, marge brute (CA − dépenses), décomposition tissus / autres.
- **Rapports** : PDF (WeasyPrint) et Excel (openpyxl).
- **Notifications** : in-app, priorités, liens d'action.
- **Back-office éditeur** : gestion des ateliers, plans, abonnements, journal d'audit.

## Stack technique

- **Backend** : Python 3.13, Django 5.2, PostgreSQL 16, psycopg 3.2.
- **PDF** : WeasyPrint 70 (GTK3 requis sous Windows, `libpango` + `libcairo` sous Linux).
- **Excel** : openpyxl 3.1.
- **Images** : Pillow 13 (WebP, thumbnails, srcset).
- **Frontend** : rendu serveur Django Templates, Bootstrap 5.3, Bootstrap Icons, Chart.js 4.4, JavaScript vanilla. **Aucun CDN** — tous les assets sont vendorisés dans `static/vendor/`.
- **Design system** : « Atelier Moderne » — indigo profond `#0b1428`, laiton `#c9a961`, neutres stone, polices Inter (UI) et JetBrains Mono (chiffres).
- **Tests** : pytest 9.2 + pytest-django 4.14. **État de référence : 464 passed, 0 échec.**

## Architecture

Monolithe modulaire Django organisé par domaine métier (une application Django par domaine) :
