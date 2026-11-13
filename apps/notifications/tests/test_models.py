from __future__ import annotations

import pytest

from apps.accounts.models import User
from apps.notifications.models import Notification
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Notif Model")
    user = User.objects.create_user(
        email="n@n.test", password="x", first_name="N", last_name="U",
        tenant=tenant, role=User.Role.OWNER,
    )
    return tenant, user


@pytest.mark.django_db
def test_notification_inherits_tenant(ctx):
    _, user = ctx
    n = Notification.objects.create(
        recipient=user, notification_type=Notification.Type.INFO, title="Test"
    )
    assert n.tenant == user.tenant
    assert n.is_read is False


@pytest.mark.django_db
def test_notification_mark_read(ctx):
    _, user = ctx
    n = Notification.objects.create(
        recipient=user, notification_type=Notification.Type.INFO, title="Test"
    )
    n.mark_read()
    assert n.is_read is True
    assert n.read_at is not None