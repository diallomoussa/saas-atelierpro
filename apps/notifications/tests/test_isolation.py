from __future__ import annotations

import pytest
from django.test import Client as HttpClient
from django.urls import reverse

from apps.accounts.models import User
from apps.notifications.models import Notification
from apps.tenants.models import Tenant


@pytest.fixture
def setup_two(db):
    t1 = Tenant.objects.create(name="A")
    t2 = Tenant.objects.create(name="B")
    o1 = User.objects.create_user(email="a@a.n", password="x", first_name="A", last_name="A", tenant=t1, role=User.Role.OWNER)
    o2 = User.objects.create_user(email="b@b.n", password="x", first_name="B", last_name="B", tenant=t2, role=User.Role.OWNER)
    notif_a = Notification.objects.create(tenant=t1, recipient=o1, notification_type=Notification.Type.INFO, title="NotifA")
    notif_b = Notification.objects.create(tenant=t2, recipient=o2, notification_type=Notification.Type.INFO, title="NotifB")
    return t1, t2, o1, o2, notif_a, notif_b


@pytest.mark.django_db
def test_list_isolated(setup_two):
    t1, t2, o1, o2, notif_a, notif_b = setup_two
    http = HttpClient()
    http.force_login(o1)
    content = http.get(reverse("notifications:list")).content.decode()
    assert "NotifA" in content
    assert "NotifB" not in content


@pytest.mark.django_db
def test_cannot_mark_other_users_notification(setup_two):
    t1, t2, o1, o2, notif_a, notif_b = setup_two
    http = HttpClient()
    http.force_login(o1)
    response = http.post(reverse("notifications:mark_read", args=[notif_b.pk]))
    assert response.status_code == 404
    notif_b.refresh_from_db()
    assert notif_b.is_read is False