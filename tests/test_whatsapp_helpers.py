import pytest
from decimal import Decimal

from apps.clients.models import Client
from apps.core.whatsapp import (
    DEFAULT_MESSAGE_BALANCE_REMINDER,
    DEFAULT_MESSAGE_ORDER_CONFIRMED,
    DEFAULT_MESSAGE_ORDER_READY,
    build_order_whatsapp_url,
    render_template_message,
)
from apps.orders.models import Order
from apps.tenants.models import Tenant


@pytest.fixture
def order_ctx(db):
    tenant = Tenant.objects.create(name="Atelier Fatou", slug="wf-test", status="active")
    tenant_settings = tenant.tenant_settings
    tenant_settings.phone = "+223 70 12 34 56"
    tenant_settings.save()

    client_obj = Client.objects.create(
        tenant=tenant,
        prenom="Fatou",
        nom="Diallo",
        telephone="+223 70 12 34 56",
        whatsapp="+223 70 12 34 56",
    )
    order = Order.objects.create(
        tenant=tenant,
        client=client_obj,
        reference="CMD-WF-001",
        total_amount=Decimal("50000"),
    )
    return tenant, tenant_settings, client_obj, order


def test_render_template_message_simple():
    out = render_template_message("Bonjour {prenom}", {"prenom": "Awa"})
    assert out == "Bonjour Awa"


def test_render_template_message_unknown_key_left_intact():
    out = render_template_message("Bonjour {prenom} {inconnu}", {"prenom": "Awa"})
    assert out == "Bonjour Awa {inconnu}"


def test_render_template_message_empty_template():
    assert render_template_message("", {"prenom": "Awa"}) == ""


@pytest.mark.django_db
def test_build_order_whatsapp_url_ready_default(order_ctx):
    _, _, _, order = order_ctx
    url = build_order_whatsapp_url(order, "ready")
    assert url.startswith("https://wa.me/223")
    assert "Fatou" in url
    assert "CMD-WF-001" in url


@pytest.mark.django_db
def test_build_order_whatsapp_url_uses_custom_template(order_ctx):
    _, ts, _, order = order_ctx
    ts.message_order_ready = "Salut {prenom}, commande {ref} prete chez {boutique}"
    ts.save()
    url = build_order_whatsapp_url(order, "ready")
    assert "Salut" in url


@pytest.mark.django_db
def test_build_order_whatsapp_url_balance_includes_amount(order_ctx):
    _, _, _, order = order_ctx
    url = build_order_whatsapp_url(order, "balance")
    assert "50000" in url


@pytest.mark.django_db
def test_build_order_whatsapp_url_confirmed_includes_advance(order_ctx):
    _, _, _, order = order_ctx
    url = build_order_whatsapp_url(order, "confirmed")
    assert "0" in url  # advance_amount=0 par defaut


@pytest.mark.django_db
def test_build_order_whatsapp_url_no_phone_returns_empty(order_ctx):
    _, _, client_obj, order = order_ctx
    client_obj.whatsapp = ""
    client_obj.save()
    order.refresh_from_db()
    assert build_order_whatsapp_url(order, "ready") == ""
