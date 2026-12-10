# Recette finale — Checklist 40 points

À exécuter **intégralement** avant le tag `v1.0.0-final`.
Cocher chaque point. Un point non coché = déploiement non validé.

## A. Environnement système (5)

- [ ] 1. Ubuntu 22.04/24.04 LTS, `apt upgrade` passé
- [ ] 2. `python3.13 --version` → 3.13.x
- [ ] 3. `sudo -u postgres psql --version` → 16.x
- [ ] 4. `nginx -t` → OK
- [ ] 5. `certbot --version` → installé

## B. Configuration `.env` (5)

- [ ] 6. `.env` en `chmod 600`, owner `atelierpro`
- [ ] 7. `DJANGO_SECRET_KEY` ≥ 50 chars, non commité
- [ ] 8. `DJANGO_DEBUG=False`
- [ ] 9. `DJANGO_ALLOWED_HOSTS` = domaine réel (pas de `*`)
- [ ] 10. `DJANGO_CSRF_TRUSTED_ORIGINS` avec scheme `https://`

## C. Base de données (5)

- [ ] 11. `python manage.py migrate` → 0 pending
- [ ] 12. `\dn+ public` → Owner = `atelierpro`
- [ ] 13. User `atelierpro` connectable par TCP localhost
- [ ] 14. Superuser `saas_admin` créé (email + password notés)
- [ ] 15. `pg_hba.conf` : `host all all 127.0.0.1/32 scram-sha-256`

## D. Application (10)

- [ ] 16. `python manage.py check` → 0 issue
- [ ] 17. `collectstatic` → `staticfiles/` peuplé (> 2 Mo)
- [ ] 18. `systemctl status atelierpro` → `active (running)`
- [ ] 19. `curl -I https://DOMAIN/` → 200 ou 302
- [ ] 20. `curl -I https://DOMAIN/admin/login/` → 200
- [ ] 21. `curl -I https://DOMAIN/static/css/app.css` → 200 + `text/css`
- [ ] 22. `curl -I https://DOMAIN/sitemap.xml` → 200
- [ ] 23. Login `/admin/` avec saas_admin → back-office OK
- [ ] 24. Login owner + dashboard tenant OK
- [ ] 25. PDF + Excel `/dashboard/reports/` → 200 (avec tenant + subscription active)

## E. Sécurité (8)

- [ ] 26. `python manage.py check --deploy` → **0 warning** (prod, pas VM)
- [ ] 27. HTTPS forcé (Let's Encrypt actif, redirection HTTP→HTTPS)
- [ ] 28. HSTS actif (`Strict-Transport-Security` header visible)
- [ ] 29. Cookies `Secure` + `HttpOnly`
- [ ] 30. CSP header visible (`Content-Security-Policy`)
- [ ] 31. PostgreSQL non exposé (`ss -tlnp | grep 5432` → localhost seulement)
- [ ] 32. UFW : `sudo ufw status` → 22, 80, 443 ouverts, reste fermé
- [ ] 33. `/opt/atelierpro` en `751` (traversable par www-data)

## F. Sauvegardes (4)

- [ ] 34. `sudo -u atelierpro bash deploy/backup.sh` → `Backup OK` + dump > 100 Ko
- [ ] 35. Cron quotidien 03:00 configuré (`crontab -u atelierpro -l`)
- [ ] 36. Restore testé sur DB de test (`atelierpro_restore_test`) → tables + données OK
- [ ] 37. Backup hors-site configuré (rsync / S3 / autre VPS) **ou** plan documenté

## G. Monitoring / Logs (3)

- [ ] 38. `journalctl -u atelierpro -n 100` → aucune erreur 500
- [ ] 39. `tail /var/log/nginx/error.log` → aucune erreur
- [ ] 40. Rotation systemd configurée (`/etc/systemd/journald.conf` : `SystemMaxUse=500M`)

---

**Validation** : signature + date

- Validé par : ______________________
- Date : ______________________
- Version : `v1.0.0-final`
- Commit SHA : ______________________