# Sécurité — AtelierPro

Documentation des mesures de sécurité appliquées au projet.

## 1. Isolation multi-tenant

### Mécanismes actifs
- **Managers tenant-aware** (`TenantManager`) : tout modèle héritant de
  `TenantAwareModel` filtre automatiquement par `current_tenant`.
- **Fail-safe** : sans contexte tenant, le manager renvoie `qs.none()`
  (ensemble vide) — aucune fuite possible même en cas d'oubli du middleware.
- **Middleware `TenantMiddleware`** : pose le tenant courant pour chaque
  requête, basé sur `request.user.tenant`.
- **Tests globaux** (`tests/test_isolation_global.py`) : sweep automatique
  sur tous les modèles tenant-aware.

### Défense en profondeur (optionnelle) : Row-Level Security PostgreSQL
Le script `docs/deploy/rls_postgresql.sql` fournit une activation de la
RLS PostgreSQL. Non activé par défaut (l'isolation applicative est
suffisante pour le MVP). À activer en production mature, avec tests.

**Activation manuelle :**
1. Exécuter le script sur la base de production.
2. Modifier le middleware pour exécuter `SET LOCAL app.tenant_id = '...'`
   au début de chaque requête.
3. Tester : sans contexte, aucune ligne ne doit être visible.

**Attention :** le rôle `atelierpro_user` doit être **propriétaire** des
tables pour que `FORCE ROW LEVEL SECURITY` s'applique.

## 2. Authentification

- Mots de passe hashés (PBKDF2 par défaut Django).
- Politique de complexité (8+ caractères, pas uniquement numérique).
- Verrouillage après échecs répétés : à activer via `django-axes` en V1.x.
- Réinitialisation par token à durée limitée.
- Blocage à la connexion si l'atelier est suspendu ou résilié.

## 3. En-têtes de sécurité (production uniquement)

- `Strict-Transport-Security` (HSTS 1 an, includeSubDomains, preload)
- `Content-Security-Policy` (voir ci-dessous)
- `X-Frame-Options: DENY`
- `X-Content-Type-Options: nosniff`
- `Referrer-Policy: same-origin`
- Cookies `Secure`, `HttpOnly`, `SameSite=Lax`

### Content-Security-Policy (MVP)

## 7. Dépendances

### Versions minimales de sécurité
- **Pillow** ≥ 13.0 (fixe 80+ CVE de la série 11.x)
- **WeasyPrint** ≥ 70.0 (fixe 4 CVE de la série 63.x)
- **Django** ≥ 5.2.x (LTS maintenu)

### Scan automatique
- **`pip-audit`** exécuté à chaque PR (CI GitHub Actions, Étape 18)
- **Dependabot** activé sur GitHub (Étape 18)

### Procédure d'upgrade
1. `python -m pip_audit --fix` (upgrade automatique des versions compatibles).
2. `pytest -q` (non-régression).
3. `black .` (reformatage si nécessaire).
4. Commit avec préfixe `chore(deps):`.
5. Nouvelle release (SemVer) si l'upgrade touche une dépendance runtime.

### Vulnérabilités résiduelles (au moment de la rédaction)
Aucune vulnérabilité HIGH/CRITICAL connue sur les dépendances de production au
`2026-11-13`. Les vulnérabilités LOW des outils de dev (black, pytest) sont
traitées à chaque mise à jour mensuelle.