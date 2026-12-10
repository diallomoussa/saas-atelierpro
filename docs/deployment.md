# Déploiement AtelierPro — Production

Cible : VPS **Ubuntu 22.04 LTS** ou **24.04 LTS**, Gunicorn + Nginx + PostgreSQL 16 + HTTPS Let's Encrypt.

## 1. Prérequis VPS

- VPS 2 vCPU / 2 Go RAM minimum (4 Go recommandé).
- Nom de domaine pointant vers l'IP du VPS (enregistrement A).
- Accès SSH root ou sudo.
- Ports 22, 80, 443 ouverts.

## 2. Préparation système

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3.13 python3.13-venv python3-pip \
    postgresql-16 postgresql-contrib-16 \
    nginx git curl \
    libpango-1.0-0 libpangoft2-1.0-0 libcairo2 libgdk-pixbuf-2.0-0 \
    shared-mime-info