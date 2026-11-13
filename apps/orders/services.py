"""Services de l'app orders."""

from __future__ import annotations

from django.db import transaction
from django.utils import timezone

from apps.orders.models import Order


@transaction.atomic
def generate_order_reference(tenant) -> str:
    """Génère une référence unique par tenant, au format PREFIX-YYYY-NNNN.

    Utilise un verrou sur le Tenant pour sérialiser les créations
    concurrentes (évite les doublons de référence).
    """
    # Verrou : bloque toute autre création pour ce tenant
    type(tenant).objects.select_for_update().get(pk=tenant.pk)

    prefix = getattr(tenant.tenant_settings, "default_reference_prefix", "CMD") or "CMD"
    year = timezone.now().year
    year_prefix = f"{prefix}-{year}-"

    last = (
        Order.all_objects.filter(
            tenant=tenant, reference__startswith=year_prefix
        )
        .order_by("-reference")
        .first()
    )
    if last:
        seq = int(last.reference.split("-")[-1]) + 1
    else:
        seq = 1
    return f"{year_prefix}{seq:04d}"