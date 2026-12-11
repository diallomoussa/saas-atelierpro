# Release Notes

## v1.0.0 — 2026-12-11

Premiere version stable, deployee sur VM Ubuntu 24.04 + PostgreSQL 16.

### Inclus

- 15 apps Django : clients, mesures, commandes, paiements, production, employes, stocks, pret-a-porter, notifications, dashboard, saas_admin, tenants, accounts, core
- Multi-tenant strict (schema partage + tenant_id + TenantManager)
- Vitrine publique (SEO, JSON-LD, sitemap, quick view, favoris session)
- Exports PDF (WeasyPrint) et Excel (openpyxl)
- 464 tests verts
- Deploiement valide : Gunicorn 3 workers, Nginx, systemd, HTTPS Let's Encrypt
- Backup et restore testes bout en bout (43 tables)
- CI/CD GitHub Actions

### Non inclus (roadmap V1.x)

- Mobile Money automatise -> v1.2
- Multi-devises -> v1.4
- PWA hors-ligne -> v2.0
- Monitoring Sentry/UptimeRobot -> v1.1
- Impression thermique 58/80mm -> v1.1
- Onboarding guide interactif -> v1.1
- Documentation detaillee -> v1.0.1

### Regle de versioning

Le tag v1.0.0-final est fige (SHA 577a471). Ne jamais le re-pointer.
Toute correction : v1.0.1 (patch), v1.1.0 (feature), v2.0.0 (breaking).
