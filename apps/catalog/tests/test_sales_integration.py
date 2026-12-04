from __future__ import annotations
from datetime import date, timedelta
from decimal import Decimal
import pytest
from django.utils import timezone
from apps.accounts.models import User
from apps.catalog.models import ReadyToWearItem, ReadyToWearSale
from apps.payments.services import get_cash_journal, total_income
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Int")
    item = ReadyToWearItem.all_objects.create(tenant=tenant, name="Boubou", price=Decimal("25000"))
    sale = ReadyToWearSale.all_objects.create(
        tenant=tenant, reference="VTP-2026-0001", item=item,
        quantity=2, unit_price=Decimal("25000"),
    )
    return tenant, sale


@pytest.mark.django_db
def test_sale_included_in_cash_journal(ctx):
    tenant, sale = ctx
    today = date.today()
    entries = get_cash_journal(tenant, today - timedelta(days=1), today + timedelta(days=1))
    assert any(e["source"] == "sale" and e["id"] == sale.pk for e in entries)


@pytest.mark.django_db
def test_sale_included_in_total_income(ctx):
    tenant, sale = ctx
    today = date.today()
    total = total_income(tenant, today - timedelta(days=1), today + timedelta(days=1))
    assert total == Decimal("50000")


@pytest.mark.django_db
def test_sale_included_in_dashboard_kpi(ctx):
    from apps.dashboard.services import get_dashboard_kpis
    tenant, _ = ctx
    kpis = get_dashboard_kpis(tenant)
    assert kpis["revenue_month"] == Decimal("50000")