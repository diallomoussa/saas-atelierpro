"""Tests des modèles production."""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.clients.models import Client
from apps.orders.models import Order
from apps.production.models import ProductionProgress, ProductionStage
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Prod")
    client = Client.objects.create(tenant=tenant, nom="X")
    order = Order.objects.create(tenant=tenant, client=client, reference="CMD-1", total_amount=Decimal("10000"))
    stage = ProductionStage.objects.create(tenant=tenant, name="Couture", order=1)
    progress = ProductionProgress.objects.create(tenant=tenant, order=order, stage=stage)
    return tenant, order, stage, progress


@pytest.mark.django_db
def test_progress_inherits_tenant(ctx):
    tenant, order, _, _ = ctx
    client = Client.objects.create(tenant=tenant, nom="Y")
    order2 = Order.objects.create(tenant=tenant, client=client, reference="CMD-2")
    stage2 = ProductionStage.objects.create(tenant=tenant, name="Finition", order=2)
    p = ProductionProgress.objects.create(order=order2, stage=stage2)
    assert p.tenant == tenant


@pytest.mark.django_db
def test_progress_start(ctx):
    _, _, _, progress = ctx
    progress.start()
    assert progress.status == ProductionProgress.Status.IN_PROGRESS
    assert progress.started_at is not None


@pytest.mark.django_db
def test_progress_complete_from_pending(ctx):
    _, _, _, progress = ctx
    progress.complete()
    assert progress.status == ProductionProgress.Status.DONE
    assert progress.started_at is not None
    assert progress.completed_at is not None


@pytest.mark.django_db
def test_progress_complete_idempotent(ctx):
    _, _, _, progress = ctx
    progress.complete()
    completed_at = progress.completed_at
    progress.complete()
    assert progress.completed_at == completed_at