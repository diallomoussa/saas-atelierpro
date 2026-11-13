from __future__ import annotations

from decimal import Decimal

import pytest
from django.test import Client as HttpClient
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.orders.models import Order
from apps.payments.models import Expense, Payment
from apps.tenants.models import Tenant


@pytest.fixture
def setup_two(db):
    t1 = Tenant.objects.create(name="A")
    t2 = Tenant.objects.create(name="B")
    o1 = User.objects.create_user(email="a@a.p", password="x", first_name="A", last_name="A", tenant=t1, role=User.Role.OWNER)
    c1 = Client.objects.create(tenant=t1, nom="CA")
    c2 = Client.objects.create(tenant=t2, nom="CB")
    order_a = Order.objects.create(tenant=t1, client=c1, reference="CMD-A", total_amount=Decimal("10000"))
    order_b = Order.objects.create(tenant=t2, client=c2, reference="CMD-B", total_amount=Decimal("10000"))
    pay_a = Payment.objects.create(tenant=t1, order=order_a, amount=Decimal("1000"))
    pay_b = Payment.objects.create(tenant=t2, order=order_b, amount=Decimal("2000"))
    exp_a = Expense.objects.create(tenant=t1, category="fabric", amount=Decimal("500"), description="A")
    exp_b = Expense.objects.create(tenant=t2, category="fabric", amount=Decimal("600"), description="B")
    return t1, t2, o1, pay_a, pay_b, exp_a, exp_b


@pytest.mark.django_db
def test_payment_list_isolated(setup_two):
    t1, t2, o1, pay_a, pay_b, _, _ = setup_two
    http = HttpClient()
    http.force_login(o1)
    pks = [p.pk for p in http.get(reverse("payments:payment_list")).context["payments"]]
    assert pay_a.pk in pks
    assert pay_b.pk not in pks


@pytest.mark.django_db
def test_receipt_cross_tenant_forbidden(setup_two):
    t1, t2, o1, pay_a, pay_b, _, _ = setup_two
    http = HttpClient()
    http.force_login(o1)
    response = http.get(reverse("payments:receipt", args=[pay_b.pk]))
    assert response.status_code == 404


@pytest.mark.django_db
def test_expense_list_isolated(setup_two):
    t1, t2, o1, _, _, exp_a, exp_b = setup_two
    http = HttpClient()
    http.force_login(o1)
    pks = [e.pk for e in http.get(reverse("payments:expense_list")).context["expenses"]]
    assert exp_a.pk in pks
    assert exp_b.pk not in pks


@pytest.mark.django_db
def test_cash_journal_isolated(setup_two):
    t1, t2, o1, pay_a, pay_b, exp_a, exp_b = setup_two
    http = HttpClient()
    http.force_login(o1)
    entries = http.get(reverse("payments:cash_journal")).context["entries"]
    ids = [(e["source"], e["id"]) for e in entries]
    assert ("payment", pay_a.pk) in ids
    assert ("expense", exp_a.pk) in ids
    assert ("payment", pay_b.pk) not in ids
    assert ("expense", exp_b.pk) not in ids