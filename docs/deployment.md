# Deploiement AtelierPro - valide VM 2026-12-10

Prerequis : python3.13, postgresql-16, nginx, libpango-1.0-0, libpangoft2-1.0-0, libcairo2.

PostgreSQL 15+ : ALTER SCHEMA public OWNER TO atelierpro; GRANT ALL ON SCHEMA public TO atelierpro; GRANT CREATE ON SCHEMA public TO atelierpro;

.env : prefixes DJANGO_ obligatoires (DJANGO_SECRET_KEY, DJANGO_DEBUG, DJANGO_ALLOWED_HOSTS, DJANGO_CSRF_TRUSTED_ORIGINS, DJANGO_LANGUAGE_CODE, DJANGO_TIME_ZONE). DATABASE_URL sans prefixe.

manage.py : environ.Env.read_env(Path(__file__).parent / '.env', overwrite=False) AVANT setdefault.

Systemd : ExecStart finit par config.wsgi:application. UMask=0007 pour socket 660. Voir deploy/gunicorn.service.

Nginx : chmod 751 /opt/atelierpro. alias staticfiles/ (avec s). client_max_body_size 20M. Voir deploy/nginx.conf.

Verifications : curl -I https://DOMAIN/ = 200 ou 302. curl -I https://DOMAIN/static/css/app.css = 200 text/css.

Mise a jour : git pull, migrate, collectstatic, restart atelierpro.

Securite : DEBUG=False, SECRET_KEY 50+ chars, HTTPS force, pg_hba localhost, .env 600, backups quotidiens.
