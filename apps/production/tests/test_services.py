"""Tests des services production."""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.clients.models import Client
from apps.orders.models import Order
from apps.production.models import ProductionProgress, ProductionStage
from apps.production.services import (
    advance_and_sync_order,
    ensure_default_stages,
    ensure_progress_for_order,
    order_progress_summary,
)
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Svc Prod")
    client = Client.objects.create(tenant=tenant, nom="X")
    order = Order.objects.create(
        tenant=tenant, client=client, reference="CMD-1",
        total_amount=Decimal("10000"), status=Order.Status.CONFIRMED,
    )
    return tenant, order


@pytest.mark.django_db
def test_ensure_default_stages_creates_five(ctx):
    tenant, _ = ctx
    assert ProductionStage.all_objects.filter(tenant=tenant).count() == 0
    ensure_default_stages(tenant)
    assert ProductionStage.all_objects.filter(tenant=tenant).count() == 5


@pytest.mark.django_db
def test_ensure_default_stages_idempotent(ctx):
    tenant, _ = ctx
    ensure_default_stages(tenant)
    ensure_default_stages(tenant)
    assert ProductionStage.all_objects.filter(tenant=tenant).count() == 5


@pytest.mark.django_db
def test_ensure_progress_for_order(ctx):
    tenant, order = ctx
    ensure_default_stages(tenant)
    ensure_progress_for_order(order)
    assert ProductionProgress.all_objects.filter(order=order).count() == 5
    # idempotent
    ensure_progress_for_order(order)
    assert ProductionProgress.all_objects.filter(order=order).count() == 5


@pytest.mark.django_db
def test_progress_summary(ctx):
    tenant, order = ctx
    ensure_default_stages(tenant)
    ensure_progress_for_order(order)
    progs = ProductionProgress.all_objects.filter(order=order).order_by("stage__order")
    progs[0].complete()
    progs[1].start()
    summary = order_progress_summary(order)
    assert summary["total"] == 5
    assert summary["done"] == 1
    assert summary["in_progress"] == 1
    assert summary["pending"] == 3
    assert summary["percent"] == 20


@pytest.mark.django_db
def test_advance_syncs_to_in_production(ctx):
    tenant, order = ctx
    ensure_default_stages(tenant)
    ensure_progress_for_order(order)
    progs = ProductionProgress.all_objects.filter(order=order).order_by("stage__order")
    progs[0].start()
    advance_and_sync_order(order)
    order.refresh_from_db()
    assert order.status == Order.Status.IN_PRODUCTION


@pytest.mark.django_db
def test_advance_syncs_to_completed(ctx):
    tenant, order = ctx
    ensure_default_stages(tenant)
    ensure_progress_for_order(order)
    progs = ProductionProgress.all_objects.filter(order=order).order_by("stage__order")
    for p in progs:
        p.complete()
    order.status = Order.Status.IN_PRODUCTION
    order.save(update_fields=["status"])
    advance_and_sync_order(order)
    order.refresh_from_db()
    assert order.status == Order.Status.COMPLETED