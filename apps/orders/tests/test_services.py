"""Tests du service de génération de référence."""

from __future__ import annotations

import pytest

from apps.clients.models import Client
from apps.orders.models import Order
from apps.orders.services import generate_order_reference
from apps.tenants.models import Tenant


@pytest.mark.django_db
def test_generate_reference_first():
    tenant = Tenant.objects.create(name="Ref Atelier")
    ref = generate_order_reference(tenant)
    import datetime
    year = datetime.date.today().year
    assert ref == f"CMD-{year}-0001"


@pytest.mark.django_db
def test_generate_reference_increments():
    tenant = Tenant.objects.create(name="Ref Atelier 2")
    client = Client.objects.create(tenant=tenant, nom="X")
    Order.objects.create(tenant=tenant, client=client, reference=generate_order_reference(tenant))
    ref2 = generate_order_reference(tenant)
    import datetime
    year = datetime.date.today().year
    assert ref2 == f"CMD-{year}-0002"


@pytest.mark.django_db
def test_generate_reference_uses_custom_prefix():
    tenant = Tenant.objects.create(name="Ref Atelier 3")
    tenant.tenant_settings.default_reference_prefix = "ABC"
    tenant.tenant_settings.save()
    ref = generate_order_reference(tenant)
    import datetime
    year = datetime.date.today().year
    assert ref == f"ABC-{year}-0001"