# Sauvegarde et restauration AtelierPro

Script deploy/backup.sh. Ne JAMAIS sudo -u postgres pg_dump : postgres ne peut pas ecrire dans /opt/atelierpro/backups/ (700). Utiliser -h localhost -U atelierpro.

Ne JAMAIS source .env : SECRET_KEY contient des caracteres bash. Lire DATABASE_URL par grep.

Cron 03:00 quotidien : /opt/atelierpro/app/deploy/backup.sh

Restauration : pg_restore -h localhost -U atelierpro --no-owner --no-privileges. Teste 2026-12-10 : 43 tables, 2 users, 1 tenant, 1 subscription active.

Test restore mensuel obligatoire. Backup hors-site recommande.
