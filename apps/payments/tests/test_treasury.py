"""Tests du module Trésorerie."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.payments.models import Expense, Payment, TreasuryAccount, TreasuryTransfer
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Treasury")
    owner = User.objects.create_user(
        email="o@t.test", password="x", first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    return tenant, owner


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.mark.django_db
def test_create_treasury_account(ctx):
    tenant, _ = ctx
    acc = TreasuryAccount.all_objects.create(
        tenant=tenant, name="Caisse principale",
        account_type=TreasuryAccount.Type.CASH,
        initial_balance=Decimal("50000"),
    )
    assert acc.balance == Decimal("50000")


@pytest.mark.django_db
def test_balance_with_payment_and_expense(ctx):
    tenant, _ = ctx
    acc = TreasuryAccount.all_objects.create(
        tenant=tenant, name="OM", account_type=TreasuryAccount.Type.MOBILE_MONEY,
        initial_balance=Decimal("10000"),
    )
    from apps.clients.models import Client
    from apps.orders.models import Order
    client_obj = Client.all_objects.create(tenant=tenant, nom="X")
    order = Order.all_objects.create(
        tenant=tenant, client=client_obj, reference="CMD-X",
        total_amount=Decimal("10000"),
    )
    Payment.all_objects.create(
        tenant=tenant, order=order, amount=Decimal("5000"),
        treasury_account=acc,
    )
    Expense.all_objects.create(
        tenant=tenant, category="fabric", amount=Decimal("2000"),
        description="Test", treasury_account=acc,
    )
    assert acc.balance == Decimal("10000") + Decimal("5000") - Decimal("2000")


@pytest.mark.django_db
def test_transfer_creates_correct_balances(ctx):
    tenant, _ = ctx
    acc1 = TreasuryAccount.all_objects.create(
        tenant=tenant, name="A", account_type=TreasuryAccount.Type.CASH,
        initial_balance=Decimal("100000"),
    )
    acc2 = TreasuryAccount.all_objects.create(
        tenant=tenant, name="B", account_type=TreasuryAccount.Type.BANK,
        initial_balance=Decimal("0"),
    )
    TreasuryTransfer.all_objects.create(
        tenant=tenant, from_account=acc1, to_account=acc2,
        amount=Decimal("30000"),
    )
    assert acc1.balance == Decimal("70000")
    assert acc2.balance == Decimal("30000")


@pytest.mark.django_db
def test_treasury_list_view(logged, ctx):
    tenant, _ = ctx
    TreasuryAccount.all_objects.create(tenant=tenant, name="Test", account_type="cash")
    response = logged.get(reverse("payments:treasury_list"))
    assert response.status_code == 200
    assert "Test" in response.content.decode()


@pytest.mark.django_db
def test_transfer_view(logged, ctx):
    tenant, _ = ctx
    acc1 = TreasuryAccount.all_objects.create(tenant=tenant, name="A", account_type="cash", initial_balance=Decimal("50000"))
    acc2 = TreasuryAccount.all_objects.create(tenant=tenant, name="B", account_type="bank")
    response = logged.post(reverse("payments:treasury_transfer_create"), {
        "from_account": acc1.pk, "to_account": acc2.pk,
        "amount": "20000", "transfer_date": "2026-01-01", "notes": "",
    })
    assert response.status_code == 302
    assert TreasuryTransfer.all_objects.count() == 1


@pytest.mark.django_db
def test_treasury_isolation(client):
    t1 = Tenant.objects.create(name="A")
    t2 = Tenant.objects.create(name="B")
    o1 = User.objects.create_user(email="a@a.t", password="x", first_name="A", last_name="A", tenant=t1, role=User.Role.OWNER)
    TreasuryAccount.all_objects.create(tenant=t1, name="CompteA", account_type="cash")
    TreasuryAccount.all_objects.create(tenant=t2, name="CompteB", account_type="cash")
    client.force_login(o1)
    content = client.get(reverse("payments:treasury_list")).content.decode()
    assert "CompteA" in content
    assert "CompteB" not in content