"""Services de l'app payments."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from django.db.models import Sum

from apps.payments.models import Expense, Payment


def get_cash_journal(tenant, start_date, end_date) -> list[dict]:
    """Retourne le journal de caisse fusionné (paiements + dépenses + ventes)."""
    from apps.catalog.models import ReadyToWearSale

    payments = Payment.all_objects.filter(
        tenant=tenant,
        payment_date__range=(start_date, end_date),
        is_deleted=False,
    ).select_related("order")
    expenses = Expense.all_objects.filter(
        tenant=tenant,
        expense_date__range=(start_date, end_date),
        is_deleted=False,
    )
    sales = ReadyToWearSale.all_objects.filter(
        tenant=tenant,
        sale_date__range=(start_date, end_date),
        is_deleted=False,
    ).select_related("client").prefetch_related("lines")

    entries = []
    for p in payments:
        entries.append({
            "date": p.payment_date,
            "label": f"Paiement {p.order.reference}",
            "type": "in",
            "amount": p.amount,
            "id": p.pk,
            "source": "payment",
        })
    from apps.inventory.models import StockMovement

    for e in expenses:
        # all_objects obligatoire : StockMovement utilise TenantManager
        # qui renvoie qs.none() hors middleware.
        linked_movement = (
            StockMovement.all_objects.filter(expense=e, is_deleted=False)
            .select_related("stock_item")
            .first()
        )
        linked_item = linked_movement.stock_item if linked_movement else None
        entries.append({
            "date": e.expense_date,
            "label": f"{e.get_category_display()} — {e.description}",
            "type": "out",
            "amount": e.amount,
            "id": e.pk,
            "source": "expense",
            "linked_stock_item": linked_item,
        })
    for s in sales:
        article_count = s.lines.count()
        entries.append({
            "date": s.sale_date,
            "label": f"Vente {s.reference} — {article_count} article{'s' if article_count > 1 else ''}",
            "type": "in",
            "amount": s.total_price,
            "id": s.pk,
            "source": "sale",
        })

    entries.sort(key=lambda x: (x["date"], x["id"]))
    balance = Decimal("0")
    for e in entries:
        if e["type"] == "in":
            balance += e["amount"]
        else:
            balance -= e["amount"]
        e["balance"] = balance

    return entries

def total_income(tenant, start_date: date, end_date: date) -> Decimal:
    from apps.catalog.models import ReadyToWearSale
    from django.db.models import Sum as _Sum

    payments_total = (
        Payment.all_objects.filter(
            tenant=tenant,
            payment_date__range=(start_date, end_date),
            is_deleted=False,
        ).aggregate(total=_Sum("amount"))["total"]
        or Decimal("0")
    )
    sales_total = (
        ReadyToWearSale.all_objects.filter(
            tenant=tenant,
            sale_date__range=(start_date, end_date),
            is_deleted=False,
        ).aggregate(total=_Sum("total_price"))["total"]
        or Decimal("0")
    )
    return payments_total + sales_total


def total_expenses(tenant, start_date: date, end_date: date) -> Decimal:
    return (
        Expense.all_objects.filter(
            tenant=tenant,
            expense_date__range=(start_date, end_date),
            is_deleted=False,
        ).aggregate(total=Sum("amount"))["total"]
        or Decimal("0")
    )