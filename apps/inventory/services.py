"""Services de l'app inventory.

La mise à jour de la quantité est centralisée ici pour garantir
l'atomicité (verrou ligne) et la cohérence (StockItem.quantity toujours
reflète la somme des mouvements).
"""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction

from apps.inventory.models import StockItem, StockMovement


@transaction.atomic
def record_movement(
    *,
    stock_item: StockItem,
    movement_type: str,
    quantity: Decimal,
    reason: str = "",
    created_by=None,
) -> StockMovement:
    """Enregistre un mouvement et met à jour atomiquement la quantité.

    Règles :
      - `in` : quantité positive, ajoutée au stock.
      - `out` : quantité positive convertie en négative, retirée.
      - `adjustment` : quantité signée, appliquée telle quelle.

    Lève ValueError si la sortie excède le stock disponible.
    """
    if movement_type == StockMovement.Type.IN:
        if quantity <= 0:
            raise ValueError("La quantité d'entrée doit être positive.")
        signed = quantity
    elif movement_type == StockMovement.Type.OUT:
        if quantity <= 0:
            raise ValueError("La quantité de sortie doit être positive.")
        signed = -quantity
    elif movement_type == StockMovement.Type.ADJUSTMENT:
        signed = quantity
    else:
        raise ValueError(f"Type de mouvement invalide : {movement_type}")

    # Verrouillage de la ligne pour éviter les race conditions
    locked = StockItem.all_objects.select_for_update().get(pk=stock_item.pk)
    new_quantity = locked.quantity + signed
    if new_quantity < 0:
        raise ValueError(
            f"Stock insuffisant : disponible {locked.quantity}, demandé {abs(signed)}."
        )

    movement = StockMovement.all_objects.create(
        tenant=locked.tenant,
        stock_item=locked,
        movement_type=movement_type,
        quantity=signed,
        reason=reason,
        created_by=created_by,
    )

    locked.quantity = new_quantity
    locked.save(update_fields=["quantity", "updated_at"])
    return movement


def low_stock_items(tenant) -> list[StockItem]:
    """Retourne les articles dont la quantité ≤ seuil d'alerte."""
    from django.db.models import F

    return list(
        StockItem.all_objects.filter(
            tenant=tenant, is_deleted=False, quantity__lte=F("threshold_alert")
        ).order_by("name")
    )