import pytest
from decimal import Decimal

from apps.clients.models import Client
from apps.orders.models import Order
from apps.tenants.models import Tenant


@pytest.fixture
def order(db):
    tenant = Tenant.objects.create(name="Atelier Test", slug="props-test", status="active")
    ts = tenant.tenant_settings
    ts.phone = "+223 70 12 34 56"
    ts.save()

    client_obj = Client.objects.create(
        tenant=tenant,
        prenom="Awa",
        nom="Traore",
        whatsapp="+223 76 00 00 00",
    )
    return Order.objects.create(
        tenant=tenant,
        client=client_obj,
        reference="CMD-PROP-001",
        total_amount=Decimal("30000"),
    )


@pytest.mark.django_db
def test_order_whatsapp_url_ready_property(order):
    url = order.whatsapp_url_ready
    assert url.startswith("https://wa.me/223")
    assert "CMD-PROP-001" in url
    assert "Awa" in url


@pytest.mark.django_db
def test_order_whatsapp_url_balance_property(order):
    url = order.whatsapp_url_balance
    assert url.startswith("https://wa.me/223")
    assert "30000" in url


@pytest.mark.django_db
def test_order_whatsapp_url_confirmed_property(order):
    url = order.whatsapp_url_confirmed
    assert url.startswith("https://wa.me/223")


@pytest.mark.django_db
def test_order_whatsapp_urls_empty_without_whatsapp(order):
    order.client.whatsapp = ""
    order.client.save()
    order.refresh_from_db()
    assert order.whatsapp_url_ready == ""
    assert order.whatsapp_url_balance == ""
    assert order.whatsapp_url_confirmed == ""
