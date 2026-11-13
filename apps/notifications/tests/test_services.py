from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.accounts.models import User
from apps.clients.models import Client
from apps.inventory.models import StockItem
from apps.notifications.models import Notification
from apps.notifications.services import generate_notifications
from apps.orders.models import Order
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Notif Svc")
    owner = User.objects.create_user(
        email="o@n.svc", password="x", first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    manager = User.objects.create_user(
        email="m@n.svc", password="x", first_name="M", last_name="M",
        tenant=tenant, role=User.Role.MANAGER,
    )
    client = Client.objects.create(tenant=tenant, nom="X")
    return tenant, owner, manager, client


@pytest.mark.django_db
def test_overdue_creates_for_each_recipient(ctx):
    tenant, owner, manager, client = ctx
    yesterday = timezone.localdate() - timedelta(days=1)
    Order.objects.create(
        tenant=tenant, client=client, reference="CMD-1",
        total_amount=Decimal("1000"), status=Order.Status.CONFIRMED,
        delivery_date=yesterday,
    )
    result = generate_notifications(tenant)
    assert result["created"] == 2  # owner + manager
    assert Notification.all_objects.filter(
        notification_type=Notification.Type.ORDER_OVERDUE
    ).count() == 2


@pytest.mark.django_db
def test_overdue_is_deduplicated(ctx):
    tenant, _, _, client = ctx
    yesterday = timezone.localdate() - timedelta(days=1)
    Order.objects.create(
        tenant=tenant, client=client, reference="CMD-1",
        total_amount=Decimal("1000"), status=Order.Status.CONFIRMED,
        delivery_date=yesterday,
    )
    generate_notifications(tenant)
    result = generate_notifications(tenant)  # 2e passage
    assert result["created"] == 0


@pytest.mark.django_db
def test_after_mark_read_new_notification_can_be_created(ctx):
    tenant, _, _, client = ctx
    yesterday = timezone.localdate() - timedelta(days=1)
    Order.objects.create(
        tenant=tenant, client=client, reference="CMD-1",
        total_amount=Decimal("1000"), status=Order.Status.CONFIRMED,
        delivery_date=yesterday,
    )
    generate_notifications(tenant)
    Notification.all_objects.update(is_read=True)
    result = generate_notifications(tenant)
    assert result["created"] == 2  # recréées car lues


@pytest.mark.django_db
def test_delivery_soon(ctx):
    tenant, _, _, client = ctx
    tomorrow = timezone.localdate() + timedelta(days=1)
    Order.objects.create(
        tenant=tenant, client=client, reference="CMD-2",
        total_amount=Decimal("1000"), status=Order.Status.CONFIRMED,
        delivery_date=tomorrow,
    )
    result = generate_notifications(tenant)
    assert Notification.all_objects.filter(
        notification_type=Notification.Type.DELIVERY_SOON
    ).count() == 2  # owner + manager


@pytest.mark.django_db
def test_stock_low(ctx):
    tenant, _, _, _ = ctx
    StockItem.objects.create(
        tenant=tenant, name="Bazin", quantity=Decimal("1"), threshold_alert=Decimal("3")
    )
    result = generate_notifications(tenant)
    assert Notification.all_objects.filter(
        notification_type=Notification.Type.STOCK_LOW
    ).count() == 2


@pytest.mark.django_db
def test_payment_pending(ctx):
    tenant, _, _, client = ctx
    o = Order.objects.create(
        tenant=tenant, client=client, reference="CMD-3",
        total_amount=Decimal("5000"), status=Order.Status.COMPLETED,
    )
    result = generate_notifications(tenant)
    assert Notification.all_objects.filter(
        notification_type=Notification.Type.PAYMENT_PENDING
    ).count() == 2