# Procédure de Sauvegarde et Restauration

## Base de données PostgreSQL

### Sauvegarde (Backup)
Exécuter sur le serveur Linux :
```bash
pg_dump -U atelierpro_user -h localhost -F c atelierpro_prod > /var/backups/atelierpro/backup_$(date +%Y%m%d_%H%M%S).dump


rsync -avz /var/www/atelierpro/media/ user@backup-server:/backups/atelierpro/media/