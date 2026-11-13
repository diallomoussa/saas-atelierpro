"""Services de l'app payments."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from django.db.models import Sum

from apps.payments.models import Expense, Payment


def get_cash_journal(tenant, start_date: date, end_date: date) -> list[dict]:
    """Retourne le journal de caisse fusionné (paiements + dépenses) trié
    par date, avec un solde cumulé.

    Chaque entrée :
        {
            "date": date,
            "label": str,
            "type": "in" | "out",
            "amount": Decimal,
            "balance": Decimal,  # solde cumulé après cette entrée
        }
    """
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
    for e in expenses:
        entries.append({
            "date": e.expense_date,
            "label": f"{e.get_category_display()} — {e.description}",
            "type": "out",
            "amount": e.amount,
            "id": e.pk,
            "source": "expense",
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
    return (
        Payment.all_objects.filter(
            tenant=tenant,
            payment_date__range=(start_date, end_date),
            is_deleted=False,
        ).aggregate(total=Sum("amount"))["total"]
        or Decimal("0")
    )


def total_expenses(tenant, start_date: date, end_date: date) -> Decimal:
    return (
        Expense.all_objects.filter(
            tenant=tenant,
            expense_date__range=(start_date, end_date),
            is_deleted=False,
        ).aggregate(total=Sum("amount"))["total"]
        or Decimal("0")
    )