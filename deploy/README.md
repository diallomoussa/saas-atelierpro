# deploy/ — Scripts de déploiement AtelierPro

Validés VM Ubuntu 24.04 + PostgreSQL 16 le 2026-12-10.

| Fichier | Rôle |
|---|---|
| `gunicorn.service` | Service systemd (3 workers, socket unix, UMask 0007) |
| `nginx.conf` | Reverse proxy (static/media + socket) |
| `backup.sh` | Sauvegarde quotidienne (pg_dump + tar media, rétention 7j) |
| `env.prod.example` | Template `.env` (à copier et remplir) |
| `deploy.sh` | Installation complète (premier déploiement) |
| `README.md` | Ce fichier |

➡️ Runbook complet avec les 11 découvertes VM : `docs/deployment.md`.

## Première installation

```bash
sudo bash deploy/deploy.sh votre-domaine.com git@github.com:user/atelierpro.git
```

## Mise à jour

```bash
sudo -u atelierpro bash -c 'cd /opt/atelierpro/app && git pull'
sudo -u atelierpro bash -c 'cd /opt/atelierpro/app && venv/bin/python manage.py migrate'
sudo -u atelierpro bash -c 'cd /opt/atelierpro/app && venv/bin/python manage.py collectstatic --noinput'
sudo systemctl restart atelierpro
```

## Backup manuel

```bash
sudo -u atelierpro bash deploy/backup.sh
```

Cron quotidien (03:00) — `sudo crontab -u atelierpro -e` :

```cron
0 3 * * * /opt/atelierpro/app/deploy/backup.sh >> /opt/atelierpro/backups/backup.log 2>&1
```