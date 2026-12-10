#!/usr/bin/env bash
# Sauvegarde quotidienne AtelierPro — validé VM 2026-12-10
set -euo pipefail

APP_DIR="/opt/atelierpro/app"
BACKUP_DIR="/opt/atelierpro/backups"
RETENTION_DAYS=7
DATE="$(date +%Y-%m-%d_%H%M)"

# ⚠️ Ne JAMAIS sourcer .env (SECRET_KEY contient ( ) & # ! +)
DATABASE_URL=$(grep -E '^DATABASE_URL=' "$APP_DIR/.env" | head -1 | cut -d= -f2-)

if [ -z "$DATABASE_URL" ]; then
    echo "ERREUR: DATABASE_URL introuvable dans $APP_DIR/.env" >&2
    exit 1
fi

DB_USER=$(echo "$DATABASE_URL" | sed -E 's|^[^:]+://([^:]+):.*|\1|')
DB_PASS=$(echo "$DATABASE_URL" | sed -E 's|^[^:]+://[^:]+:([^@]+)@.*|\1|')
DB_HOST=$(echo "$DATABASE_URL" | sed -E 's|^[^:]+://[^@]+@([^:/]+).*|\1|')
DB_PORT=$(echo "$DATABASE_URL" | sed -E 's|^[^:]+://[^@]+@[^:]+:([0-9]+)/.*|\1|')
DB_NAME=$(echo "$DATABASE_URL" | sed -E 's|^[^:]+://[^@]+@[^/]+/([^?]+).*|\1|')

mkdir -p "$BACKUP_DIR"

PGPASSWORD="$DB_PASS" pg_dump \
    -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" \
    -Fc -d "$DB_NAME" \
    -f "$BACKUP_DIR/db_${DATE}.dump"

if [ -d "$APP_DIR/media" ] && [ -n "$(ls -A "$APP_DIR/media" 2>/dev/null)" ]; then
    tar -czf "$BACKUP_DIR/media_${DATE}.tar.gz" -C "$APP_DIR" media
else
    echo "media/ vide, pas d'archive"
fi

find "$BACKUP_DIR" -type f -mtime +${RETENTION_DAYS} -delete

echo "[$(date -Iseconds)] Backup OK → $BACKUP_DIR"
ls -lh "$BACKUP_DIR" | tail -5