"""Tests du stock prêt-à-porter."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.catalog.models import ReadyToWearItem, ReadyToWearSale
from apps.catalog.services import adjust_stock, record_sale
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Stock")
    owner = User.objects.create_user(
        email="o@stock.test", password="x",
        first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    couturier = User.objects.create_user(
        email="c@stock.test", password="x",
        first_name="C", last_name="C",
        tenant=tenant, role=User.Role.COUTURIER,
    )
    item = ReadyToWearItem.all_objects.create(
        tenant=tenant, name="Boubou", price=Decimal("25000"),
        stock_quantity=5, stock_alert_threshold=2,
    )
    return tenant, owner, couturier, item


# ----------------------------------------------------------------------
# Propriétés du modèle
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_is_low_stock(ctx):
    _, _, _, item = ctx
    assert item.is_low_stock is False  # 5 > 2
    item.stock_quantity = 2
    assert item.is_low_stock is True
    item.stock_quantity = 0
    assert item.is_low_stock is True
    assert item.is_out_of_stock is True


@pytest.mark.django_db
def test_is_purchasable(ctx):
    _, _, _, item = ctx
    assert item.is_purchasable is True
    item.stock_quantity = 0
    assert item.is_purchasable is False
    item.stock_quantity = 5
    item.is_available = False
    assert item.is_purchasable is False


# ----------------------------------------------------------------------
# Décrément à la vente
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_record_sale_decrements_stock(ctx):
    tenant, owner, _, item = ctx
    record_sale(
        tenant=tenant,
        lines=[{"item": item, "quantity": 2, "unit_price": Decimal("25000")}],
        payment_method="cash",
        sold_by=owner,
    )
    item.refresh_from_db()
    assert item.stock_quantity == 3
    assert item.last_stock_updated_by == owner


@pytest.mark.django_db
def test_record_sale_allows_negative_stock(ctx):
    """Vente même si stock insuffisant (overbooking toléré)."""
    tenant, _, _, item = ctx
    record_sale(
        tenant=tenant,
        lines=[{"item": item, "quantity": 10, "unit_price": Decimal("25000")}],
        payment_method="cash",
    )
    item.refresh_from_db()
    assert item.stock_quantity == -5


# ----------------------------------------------------------------------
# Ajustement manuel
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_adjust_stock(ctx):
    _, owner, _, item = ctx
    adjust_stock(item=item, new_quantity=20, reason="Réappro", adjusted_by=owner)
    item.refresh_from_db()
    assert item.stock_quantity == 20
    assert item.last_stock_updated_by == owner


@pytest.mark.django_db
def test_adjust_stock_negative_requires_reason(ctx):
    _, _, _, item = ctx
    with pytest.raises(ValueError, match="raison"):
        adjust_stock(item=item, new_quantity=-1, reason="")


# ----------------------------------------------------------------------
# Vue d'ajustement (accès)
# ----------------------------------------------------------------------
@pytest.mark.django_db
def test_stock_adjust_owner_allowed(client, ctx):
    _, owner, _, item = ctx
    client.force_login(owner)
    response = client.post(
        reverse("catalog:stock_adjust", args=[item.pk]),
        {"new_quantity": "15", "reason": "Inventaire"},
    )
    assert response.status_code == 302
    item.refresh_from_db()
    assert item.stock_quantity == 15


@pytest.mark.django_db
def test_stock_adjust_couturier_forbidden(client, ctx):
    _, _, couturier, item = ctx
    client.force_login(couturier)
    response = client.post(
        reverse("catalog:stock_adjust", args=[item.pk]),
        {"new_quantity": "15", "reason": "Test"},
    )
    assert response.status_code == 403


@pytest.mark.django_db
def test_stock_adjust_isolated(client):
    """Un owner ne peut pas ajuster le stock d'un article d'un autre tenant."""
    t1 = Tenant.objects.create(name="A")
    t2 = Tenant.objects.create(name="B")
    o1 = User.objects.create_user(
        email="a@a.stk", password="x", first_name="A", last_name="A",
        tenant=t1, role=User.Role.OWNER,
    )
    item_b = ReadyToWearItem.all_objects.create(
        tenant=t2, name="Hidden", price=Decimal("10000"), stock_quantity=3,
    )
    client.force_login(o1)
    response = client.post(
        reverse("catalog:stock_adjust", args=[item_b.pk]),
        {"new_quantity": "99", "reason": "Hack"},
    )
    assert response.status_code == 404
    item_b.refresh_from_db()
    assert item_b.stock_quantity == 3