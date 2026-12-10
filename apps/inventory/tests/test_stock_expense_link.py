"""Tests du lien StockMovement ↔ Expense."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.inventory.models import StockItem, StockMovement
from apps.payments.models import Expense
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Stock Compta")
    owner = User.objects.create_user(
        email="o@stock.test", password="x",
        first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    item = StockItem.all_objects.create(
        tenant=tenant, name="Bazin riche", category="fabric",
        unit="m", quantity=Decimal("5"), purchase_price=Decimal("2500"),
    )
    return tenant, owner, item


@pytest.mark.django_db
def test_entry_with_expense_creates_both(ctx):
    from apps.inventory.services import record_stock_entry_with_expense

    tenant, owner, item = ctx
    movement = record_stock_entry_with_expense(
        stock_item=item,
        quantity=Decimal("10"),
        unit_purchase_price=Decimal("2500"),
        create_expense=True,
        reason="Achat Tissu Plus",
        created_by=owner,
    )

    # Mouvement créé
    assert movement.movement_type == StockMovement.Type.IN
    assert movement.quantity == Decimal("10")
    assert movement.unit_purchase_price == Decimal("2500")

    # Dépense créée et liée
    assert movement.expense is not None
    assert movement.expense.amount == Decimal("25000")  # 10 × 2500
    assert movement.expense.category == Expense.Category.FABRIC
    assert "Bazin riche" in movement.expense.description

    # Stock incrémenté
    item.refresh_from_db()
    assert item.quantity == Decimal("15")  # 5 + 10


@pytest.mark.django_db
def test_entry_without_expense(ctx):
    from apps.inventory.services import record_stock_entry_with_expense

    tenant, owner, item = ctx
    movement = record_stock_entry_with_expense(
        stock_item=item,
        quantity=Decimal("5"),
        unit_purchase_price=Decimal("2500"),
        create_expense=False,
    )

    assert movement.expense is None
    assert Expense.all_objects.filter(tenant=tenant).count() == 0

    item.refresh_from_db()
    assert item.quantity == Decimal("10")


@pytest.mark.django_db
def test_entry_requires_price_for_expense(ctx):
    from apps.inventory.services import record_stock_entry_with_expense

    tenant, owner, item = ctx
    with pytest.raises(ValueError, match="prix d'achat"):
        record_stock_entry_with_expense(
            stock_item=item,
            quantity=Decimal("5"),
            unit_purchase_price=None,
            create_expense=True,
        )


@pytest.mark.django_db
def test_entry_view_get(ctx, client):
    tenant, owner, item = ctx
    client.force_login(owner)
    response = client.get(reverse("inventory:stock_entry_create", args=[item.pk]))
    assert response.status_code == 200
    assert "Bazin riche" in response.content.decode()


@pytest.mark.django_db
def test_entry_view_post(ctx, client):
    tenant, owner, item = ctx
    client.force_login(owner)
    response = client.post(
        reverse("inventory:stock_entry_create", args=[item.pk]),
        {
            "quantity": "10",
            "unit_purchase_price": "2500",
            "create_expense": "on",
            "expense_category": Expense.Category.FABRIC,
            "reason": "Achat Tissu Plus",
        },
    )
    assert response.status_code == 302
    item.refresh_from_db()
    assert item.quantity == Decimal("15")
    assert Expense.all_objects.filter(tenant=tenant).count() == 1
    assert StockMovement.all_objects.filter(expense__isnull=False).count() == 1


@pytest.mark.django_db
def test_cash_journal_shows_linked_stock(ctx, client):
    from apps.inventory.services import record_stock_entry_with_expense
    from apps.payments.services import get_cash_journal
    from datetime import date, timedelta

    tenant, owner, item = ctx
    record_stock_entry_with_expense(
        stock_item=item,
        quantity=Decimal("10"),
        unit_purchase_price=Decimal("2500"),
        create_expense=True,
    )
    today = date.today()
    entries = get_cash_journal(tenant, today - timedelta(days=1), today + timedelta(days=1))
    expense_entries = [e for e in entries if e["source"] == "expense"]
    assert len(expense_entries) == 1
    assert expense_entries[0]["linked_stock_item"] == item


@pytest.mark.django_db
def test_expense_isolated_between_tenants(ctx):
    """Un mouvement lié à une dépense reste isolé par tenant."""
    from apps.inventory.services import record_stock_entry_with_expense

    tenant, owner, item = ctx
    other_tenant = Tenant.objects.create(name="Autre Atelier")
    other_item = StockItem.all_objects.create(
        tenant=other_tenant, name="Autre tissu", purchase_price=Decimal("1000"),
    )

    record_stock_entry_with_expense(
        stock_item=other_item,
        quantity=Decimal("2"),
        unit_purchase_price=Decimal("1000"),
        create_expense=True,
    )

    # Aucune dépense pour le premier tenant
    assert Expense.all_objects.filter(tenant=tenant).count() == 0
    assert Expense.all_objects.filter(tenant=other_tenant).count() == 1