"""Services de l'app catalog."""

from __future__ import annotations

import logging
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from apps.catalog.models import Collection, ReadyToWearItem, ReadyToWearSale, ReadyToWearSaleLine

logger = logging.getLogger(__name__)


@transaction.atomic
def generate_sale_reference(tenant) -> str:
    """Génère une référence unique par tenant : VTP-YYYY-NNNN."""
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
    tenant,
    lines: list[dict],
    payment_method: str,
    client=None,
    sold_by=None,
    notes: str = "",
) -> ReadyToWearSale:
    """Enregistre une vente prêt-à-porter multi-lignes.

    `lines` est une liste de dicts :
        [{"item": <ReadyToWearItem>, "quantity": int, "unit_price": Decimal}, ...]

    Pour chaque ligne :
      - valide la quantité et le prix,
      - crée la ligne,
      - décrémente le stock de l'article (overbooking toléré).

    La référence de vente est générée avant la création des lignes.
    """
    if not lines:
        raise ValueError("Au moins un article est requis pour enregistrer une vente.")

    reference = generate_sale_reference(tenant)
    sale = ReadyToWearSale.all_objects.create(
        tenant=tenant,
        reference=reference,
        payment_method=payment_method,
        client=client,
        sold_by=sold_by,
        notes=notes,
    )

    for line_data in lines:
        item = line_data["item"]
        quantity = int(line_data["quantity"])
        unit_price = Decimal(line_data["unit_price"])

        # Isolation stricte : l'article doit appartenir au même tenant
        if item.tenant_id != tenant.pk:
            raise ValueError(
                f"L'article « {item.name} » n'appartient pas à cet atelier."
            )

        if quantity < 1:
            raise ValueError("La quantité doit être au moins 1.")
        if unit_price < 0:
            raise ValueError("Le prix ne peut pas être négatif.")

        ReadyToWearSaleLine.all_objects.create(
            tenant=tenant,
            sale=sale,
            item=item,
            quantity=quantity,
            unit_price=unit_price,
        )

        # Décrément du stock (verrou pessimiste)
        locked_item = ReadyToWearItem.all_objects.select_for_update().get(pk=item.pk)
        locked_item.stock_quantity -= quantity
        locked_item.last_stock_updated_at = timezone.now()
        locked_item.last_stock_updated_by = sold_by
        locked_item.save(
            update_fields=[
                "stock_quantity",
                "last_stock_updated_at",
                "last_stock_updated_by",
                "updated_at",
            ]
        )
        if locked_item.stock_quantity < 0:
            logger.warning(
                "Stock négatif après vente : article=%s, stock=%s, référence=%s",
                locked_item.pk,
                locked_item.stock_quantity,
                reference,
            )

    sale.recalculate_total()
    return sale


@transaction.atomic
def adjust_stock(
    *,
    item: ReadyToWearItem,
    new_quantity: int,
    reason: str = "",
    adjusted_by=None,
) -> ReadyToWearItem:
    """Ajuste manuellement le stock à une nouvelle valeur."""
    if new_quantity < 0 and not reason:
        raise ValueError(
            "Une raison est obligatoire pour mettre le stock en négatif."
        )

    locked = ReadyToWearItem.all_objects.select_for_update().get(pk=item.pk)
    old_quantity = locked.stock_quantity
    locked.stock_quantity = new_quantity
    locked.last_stock_updated_at = timezone.now()
    locked.last_stock_updated_by = adjusted_by
    locked.save(
        update_fields=[
            "stock_quantity",
            "last_stock_updated_at",
            "last_stock_updated_by",
            "updated_at",
        ]
    )

    logger.info(
        "Ajustement stock : article=%s, %s -> %s, raison=%r, par=%s",
        locked.pk,
        old_quantity,
        new_quantity,
        reason,
        getattr(adjusted_by, "pk", None),
    )
    return locked

DEFAULT_COLLECTIONS = [
    {"name": "Nouveautés", "auto_rule": "new", "order": 1},
    {"name": "Promotions", "auto_rule": "promo", "order": 2},
    {"name": "À la une", "auto_rule": "featured", "order": 3},
]


def ensure_default_collections(tenant) -> None:
    """Crée les 3 collections automatiques par défaut (idempotent)."""
    from django.utils.text import slugify

    for data in DEFAULT_COLLECTIONS:
        slug = slugify(data["name"])
        Collection.all_objects.get_or_create(
            tenant=tenant,
            slug=slug,
            defaults={
                "name": data["name"],
                "auto_rule": data["auto_rule"],
                "order": data["order"],
            },
        )