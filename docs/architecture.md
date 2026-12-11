# Architecture AtelierPro

Monolithe Django modulaire. Multi-tenant par schema partage + tenant_id.

Regle absolue : Model.all_objects.filter(parent=...) en Python pour toute relation inverse TenantAwareModel.

Decouvertes VM : manage.py lit .env avant setdefault. Tenant sans Subscription = redirect subscription-expired. saas_admin sans tenant = redirect saas-admin.

WeasyPrint : libpango + libcairo + libpangoft2-1.0-0. openpyxl dans requirements/base.txt. Aucun CDN. pytest = 464 passed.
