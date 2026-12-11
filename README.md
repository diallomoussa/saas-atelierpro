# AtelierPro

SaaS multi-tenant de gestion d'ateliers de couture (Mali, Senegal, Cote d'Ivoire).

## Stack

Python 3.13 - Django 5.2 - PostgreSQL 16 - WeasyPrint 70 - openpyxl 3.1 - Bootstrap 5.3 vendorise (aucun CDN).

## Tests

pytest -q = 464 passed, 0 echec.

## Architecture

Monolithe Django modulaire. Multi-tenant par schema partage + tenant_id. Regle absolue : Model.all_objects.filter(parent=...) pour les relations inverses.

## Documentation

- docs/architecture.md
- docs/deployment.md (runbook VM valide)
- docs/backup-restore.md
- docs/recette-finale.md
- docs/security.md

## Deploiement

Valide Ubuntu 24.04 + PostgreSQL 16 le 2026-12-10. Scripts dans deploy/.

## Statut

v1.0.0-final - pret pour pilotes (1-2 ateliers).
