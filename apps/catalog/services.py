"""Services de l'app catalog."""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.catalog.models import ReadyToWearItem, ReadyToWearSale


@transaction.atomic
def generate_sale_reference(tenant) -> str:
    """Génère une référence unique par tenant : VTP-YYYY-NNNN.

    Verrouille le Tenant pour éviter les collisions en concurrence.
    """
    # Verrou pessimiste sur le tenant
    type(tenant).objects.select_for_update().get(pk=tenant.pk)

    year = timezone.now().year
    prefix = f"VTP-{year}-"

    last = (
        ReadyToWearSale.all_objects.filter(
            tenant=tenant, reference__startswith=prefix
        )
        .order_by("-reference")
        .first()
    )
    if last:
        seq = int(last.reference.split("-")[-1]) + 1
    else:
        seq = 1
    return f"{prefix}{seq:04d}"


@transaction.atomic
def record_sale(
    *,
    item: ReadyToWearItem,
    quantity: int,
    unit_price: Decimal,
    payment_method: str,
    client=None,
    sold_by=None,
    notes: str = "",
) -> ReadyToWearSale:
    """Enregistre une vente prêt-à-porter.

    Ne touche PAS au stock (choix MVP : is_available est un drapeau manuel).
    Calcule la référence, calcule le total, crée la vente.
    """
    if quantity < 1:
        raise ValueError("La quantité doit être au moins 1.")
    if unit_price < 0:
        raise ValueError("Le prix ne peut pas être négatif.")

    reference = generate_sale_reference(item.tenant)
    sale = ReadyToWearSale.all_objects.create(
        tenant=item.tenant,
        reference=reference,
        item=item,
        quantity=quantity,
        unit_price=unit_price,
        payment_method=payment_method,
        client=client,
        sold_by=sold_by,
        notes=notes,
    )
    return sale