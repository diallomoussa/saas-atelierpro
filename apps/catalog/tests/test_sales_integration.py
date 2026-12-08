from __future__ import annotations
from datetime import date, timedelta
from decimal import Decimal
import pytest
from apps.catalog.models import ReadyToWearItem
from apps.catalog.services import record_sale
from apps.payments.services import get_cash_journal, total_income
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Int")
    item = ReadyToWearItem.all_objects.create(tenant=tenant, name="Boubou", price=Decimal("25000"))
    sale = record_sale(
        tenant=tenant,
        lines=[{"item": item, "quantity": 2, "unit_price": Decimal("25000")}],
        payment_method="cash",
    )
    return tenant, sale


@pytest.mark.django_db
def test_sale_in_cash_journal(ctx):
    tenant, sale = ctx
    today = date.today()
    entries = get_cash_journal(tenant, today - timedelta(days=1), today + timedelta(days=1))
    assert any(e["source"] == "sale" and e["id"] == sale.pk for e in entries)


@pytest.mark.django_db
def test_sale_in_total_income(ctx):
    tenant, sale = ctx
    today = date.today()
    total = total_income(tenant, today - timedelta(days=1), today + timedelta(days=1))
    assert total == Decimal("50000")