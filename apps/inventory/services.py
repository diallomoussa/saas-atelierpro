"""Services de l'app inventory.

La mise à jour de la quantité est centralisée ici pour garantir
l'atomicité (verrou ligne) et la cohérence (StockItem.quantity toujours
reflète la somme des mouvements).
"""

from __future__ import annotations

from decimal import Decimal

from django.db import transaction

from apps.inventory.models import StockItem, StockMovement
from apps.payments.models import Expense

@transaction.atomic
def record_movement(
    *,
    stock_item: StockItem,
    movement_type: str,
    quantity: Decimal,
    reason: str = "",
    unit_price=None,
    created_by=None,
) -> StockMovement:
    """Enregistre un mouvement et met à jour atomiquement la quantité."""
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
        unit_price=unit_price,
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

@transaction.atomic
def record_stock_entry_with_expense(
    *,
    stock_item: StockItem,
    quantity: Decimal,
    unit_purchase_price: Decimal | None,
    create_expense: bool = True,
    expense_category: str = Expense.Category.FABRIC,
    reason: str = "",
    created_by=None,
) -> StockMovement:
    """Enregistre une entrée de stock, avec option de créer une dépense.

    Si `create_expense=True`, une `Expense` est créée dans le module comptable
    et liée au mouvement. Le montant total est calculé automatiquement
    (quantity × unit_purchase_price).

    Tout est exécuté dans une transaction atomique : si l'un des enregistrements
    échoue, rien n'est persisté.
    """
    if quantity <= 0:
        raise ValueError("La quantité doit être strictement positive.")

    if create_expense and (unit_purchase_price is None or unit_purchase_price < 0):
        raise ValueError(
            "Un prix d'achat unitaire est requis pour créer une dépense."
        )

    # 1) Créer la dépense si demandé
    expense = None
    if create_expense:
        total_amount = quantity * unit_purchase_price
        # Toujours inclure le nom de l'article, même si un motif est fourni
        if reason:
            description = f"{reason} — {stock_item.name} ({quantity} {stock_item.get_unit_display()})"
        else:
            description = f"Achat {stock_item.name} ({quantity} {stock_item.get_unit_display()})"
        expense = Expense.all_objects.create(
            tenant=stock_item.tenant,
            category=expense_category,
            amount=total_amount,
            description=description[:255],
        )

    # 2) Créer le mouvement de stock
    movement = StockMovement.all_objects.create(
        tenant=stock_item.tenant,
        stock_item=stock_item,
        movement_type=StockMovement.Type.IN,
        quantity=quantity,
        unit_purchase_price=unit_purchase_price,
        expense=expense,
        reason=reason,
        created_by=created_by,
    )

    # 3) Mettre à jour la quantité en stock (verrou pessimiste)
    locked = StockItem.all_objects.select_for_update().get(pk=stock_item.pk)
    locked.quantity += quantity
    locked.save(update_fields=["quantity", "updated_at"])

    return movement