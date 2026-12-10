#!/usr/bin/env bash
# Premier déploiement AtelierPro — Ubuntu 22.04/24.04
# Usage : sudo bash deploy/deploy.sh <domain> <git-repo-url>
set -euo pipefail

DOMAIN="${1:?Usage: $0 <domain> <git-repo-url>}"
GIT_REPO="${2:?Usage: $0 <domain> <git-repo-url>}"
APP_DIR="/opt/atelierpro/app"
APP_USER="atelierpro"

if [ "$EUID" -ne 0 ]; then
    echo "Ce script doit tourner en root (sudo)." >&2
    exit 1
fi

echo "=== 1. Paquets système ==="
apt-get update
apt-get install -y software-properties-common
add-apt-repository -y ppa:deadsnakes/ppa
apt-get update
apt-get install -y \
    python3.13 python3.13-venv python3.13-dev \
    postgresql-16 postgresql-contrib-16 \
    nginx git curl rsync \
    libpango-1.0-0 libpangoft2-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 \
    shared-mime-info libffi-dev libjpeg-dev zlib1g-dev libwebp-dev

echo "=== 2. Utilisateur $APP_USER ==="
if ! id "$APP_USER" &>/dev/null; then
    adduser --system --group --home /opt/atelierpro --shell /bin/bash "$APP_USER"
fi
usermod -s /bin/bash "$APP_USER"

echo "=== 3. PostgreSQL ==="
DB_PASS=$(tr -dc 'A-Za-z0-9' < /dev/urandom | head -c 40)
sudo -u postgres psql <<EOF
CREATE DATABASE atelierpro_prod;
CREATE USER atelierpro WITH ENCRYPTED PASSWORD '$DB_PASS';
ALTER ROLE atelierpro SET client_encoding TO 'utf8';
ALTER ROLE atelierpro SET timezone TO 'UTC';
GRANT ALL PRIVILEGES ON DATABASE atelierpro_prod TO atelierpro;
EOF

sudo -u postgres psql -d atelierpro_prod <<EOF
ALTER SCHEMA public OWNER TO atelierpro;
GRANT ALL ON SCHEMA public TO atelierpro;
GRANT CREATE ON SCHEMA public TO atelierpro;
EOF

echo "MOT DE PASSE DB : $DB_PASS"
mkdir -p /opt/atelierpro
echo "$DB_PASS" > /opt/atelierpro/.db_password
chmod 600 /opt/atelierpro/.db_password

echo "=== 4. Code ==="
mkdir -p "$APP_DIR"
if [ ! -d "$APP_DIR/.git" ]; then
    git clone "$GIT_REPO" "$APP_DIR"
fi
chown -R "$APP_USER:$APP_USER" /opt/atelierpro
chmod 751 /opt/atelierpro

echo "=== 5. venv + deps ==="
sudo -u "$APP_USER" bash -c "
  cd $APP_DIR
  python3.13 -m venv venv
  source venv/bin/activate
  pip install --upgrade pip
  pip install -r requirements/prod.txt
"

echo "=== 6. .env ==="
SECRET=$(sudo -u "$APP_USER" "$APP_DIR/venv/bin/python" -c \
    "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")

sudo -u "$APP_USER" tee "$APP_DIR/.env" > /dev/null <<EOF
DJANGO_SETTINGS_MODULE=config.settings.prod
DJANGO_SECRET_KEY=$SECRET
DJANGO_DEBUG=False
DJANGO_ALLOWED_HOSTS=$DOMAIN,www.$DOMAIN
DJANGO_CSRF_TRUSTED_ORIGINS=https://$DOMAIN,https://www.$DOMAIN
DJANGO_LANGUAGE_CODE=fr-fr
DJANGO_TIME_ZONE=Africa/Bamako
DATABASE_URL=postgres://atelierpro:$DB_PASS@localhost:5432/atelierpro_prod
SUBSCRIPTION_ENFORCEMENT_ENABLED=True
EOF
chmod 600 "$APP_DIR/.env"
chown "$APP_USER:$APP_USER" "$APP_DIR/.env"

echo "=== 7. Migrations + static ==="
sudo -u "$APP_USER" bash -c "cd $APP_DIR && venv/bin/python manage.py migrate --noinput"
sudo -u "$APP_USER" bash -c "cd $APP_DIR && venv/bin/python manage.py collectstatic --noinput"

echo "=== 8. systemd ==="
cp "$APP_DIR/deploy/gunicorn.service" /etc/systemd/system/atelierpro.service
systemctl daemon-reload
systemctl enable --now atelierpro

echo "=== 9. Nginx ==="
sed "s/example.com/$DOMAIN/g" "$APP_DIR/deploy/nginx.conf" > /etc/nginx/sites-available/atelierpro
ln -sf /etc/nginx/sites-available/atelierpro /etc/nginx/sites-enabled/atelierpro
rm -f /etc/nginx/sites-enabled/default
nginx -t && systemctl reload nginx

echo "=== 10. HTTPS ==="
apt-get install -y certbot python3-certbot-nginx
certbot --nginx -d "$DOMAIN" -d "www.$DOMAIN" --non-interactive --agree-tos \
    --register-unsafely-without-email --redirect || \
    echo "⚠️ Certbot a échoué (DNS pas prêt ?). Relancer : sudo certbot --nginx -d $DOMAIN -d www.$DOMAIN"

echo ""
echo "===================================================="
echo " DÉPLOIEMENT TERMINÉ"
echo "===================================================="
echo " URL              : https://$DOMAIN"
echo " Admin Django     : https://$DOMAIN/admin/"
echo " Back-office SaaS : https://$DOMAIN/saas-admin/"
echo ""
echo " ⚠️ Créer le superuser :"
echo "   sudo -u $APP_USER bash -c 'cd $APP_DIR && venv/bin/python manage.py createsuperuser --first_name Admin --last_name AtelierPro --email admin@$DOMAIN'"
echo ""
echo " Mot de passe DB : /opt/atelierpro/.db_password"
echo "===================================================="