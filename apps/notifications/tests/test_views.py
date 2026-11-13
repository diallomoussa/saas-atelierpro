from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.notifications.models import Notification
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Notif Views")
    owner = User.objects.create_user(
        email="o@n.v", password="x", first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    return tenant, owner


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.mark.django_db
def test_list_requires_login(client):
    assert client.get(reverse("notifications:list")).status_code == 302


@pytest.mark.django_db
def test_list_accessible(logged, ctx):
    tenant, owner = ctx
    Notification.objects.create(
        tenant=tenant, recipient=owner, notification_type=Notification.Type.INFO, title="Hello"
    )
    response = logged.get(reverse("notifications:list"))
    assert response.status_code == 200
    assert "Hello" in response.content.decode()


@pytest.mark.django_db
def test_filter_unread(logged, ctx):
    tenant, owner = ctx
    Notification.objects.create(tenant=tenant, recipient=owner, notification_type=Notification.Type.INFO, title="NonLue")
    Notification.objects.create(tenant=tenant, recipient=owner, notification_type=Notification.Type.INFO, title="Lue", is_read=True)
    content = logged.get(reverse("notifications:list") + "?mode=unread").content.decode()
    assert "NonLue" in content
    assert ">Lue<" not in content


@pytest.mark.django_db
def test_mark_read(logged, ctx):
    tenant, owner = ctx
    n = Notification.objects.create(
        tenant=tenant, recipient=owner, notification_type=Notification.Type.INFO, title="Test",
    )
    response = logged.post(reverse("notifications:mark_read", args=[n.pk]))
    assert response.status_code == 302
    n.refresh_from_db()
    assert n.is_read is True


@pytest.mark.django_db
def test_mark_all_read(logged, ctx):
    tenant, owner = ctx
    Notification.objects.create(tenant=tenant, recipient=owner, notification_type=Notification.Type.INFO, title="A")
    Notification.objects.create(tenant=tenant, recipient=owner, notification_type=Notification.Type.INFO, title="B")
    logged.post(reverse("notifications:mark_all_read"))
    assert Notification.all_objects.filter(recipient=owner, is_read=False).count() == 0