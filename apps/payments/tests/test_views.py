from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.orders.models import Order
from apps.payments.models import Payment
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier V")
    owner = User.objects.create_user(email="o@v.pay", password="x", first_name="O", last_name="O", tenant=tenant, role=User.Role.OWNER)
    client = Client.objects.create(tenant=tenant, nom="X")
    order = Order.objects.create(tenant=tenant, client=client, reference="CMD-1", total_amount=Decimal("20000"))
    return tenant, owner, client, order


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.mark.django_db
def test_payment_create_valid(logged, ctx):
    _, _, _, order = ctx
    response = logged.post(
        reverse("payments:payment_create", args=[order.pk]),
        {"amount": "5000", "method": "cash", "reference": ""},
    )
    assert response.status_code == 302
    assert Payment.all_objects.count() == 1
    assert Payment.all_objects.get().amount == Decimal("5000")


@pytest.mark.django_db
def test_payment_exceeds_total_rejected(logged, ctx):
    _, _, _, order = ctx
    response = logged.post(
        reverse("payments:payment_create", args=[order.pk]),
        {"amount": "25000", "method": "cash", "reference": ""},
    )
    assert response.status_code == 200  # formulaire revalidé
    assert Payment.all_objects.count() == 0


@pytest.mark.django_db
def test_expense_create(logged, ctx):
    response = logged.post(
        reverse("payments:expense_create"),
        {"category": "fabric", "amount": "3000", "description": "Bazin"},
    )
    assert response.status_code == 302
    from apps.payments.models import Expense
    assert Expense.all_objects.count() == 1


@pytest.mark.django_db
def test_cash_journal_accessible(logged):
    response = logged.get(reverse("payments:cash_journal"))
    assert response.status_code == 200