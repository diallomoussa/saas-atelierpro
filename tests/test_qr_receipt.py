import pytest
from decimal import Decimal

from django.test import Client as DjangoTestClient
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.core.qr import qr_data_uri
from apps.orders.models import Order
from apps.tenants.models import Tenant


# ============================================================
# Tests unitaires qr_data_uri
# ============================================================

def test_qr_data_uri_returns_png_data_uri():
    uri = qr_data_uri("https://example.com/suivi/abc")
    assert uri.startswith("data:image/png;base64,")
    assert len(uri) > 500


def test_qr_data_uri_empty_returns_empty_string():
    assert qr_data_uri("") == ""
    assert qr_data_uri(None) == ""


def test_qr_data_uri_different_inputs_differ():
    uri1 = qr_data_uri("https://example.com/a")
    uri2 = qr_data_uri("https://example.com/b")
    assert uri1 != uri2


# ============================================================
# Tests integration PDF
# ============================================================

@pytest.fixture
def owner_with_order(db):
    tenant = Tenant.objects.create(name="Atelier QR", slug="qr-test", status="active")
    ts = tenant.tenant_settings
    ts.phone = "+223 70 12 34 56"
    ts.save()

    owner = User.objects.create_user(
        email="owner-qr@test.local",
        password="test1234",
        first_name="Owner",
        last_name="QR",
        role="owner",
        tenant=tenant,
    )
    client_obj = Client.objects.create(
        tenant=tenant, prenom="Awa", nom="Traore",
        whatsapp="+223 76 00 00 00",
    )
    order = Order.objects.create(
        tenant=tenant,
        client=client_obj,
        reference="CMD-QR-001",
        total_amount=Decimal("30000"),
    )
    return tenant, owner, order


@pytest.mark.django_db
def test_pdf_receipt_contains_qr(owner_with_order):
    _, owner, order = owner_with_order
    test_client = DjangoTestClient()
    test_client.force_login(owner)

    url = reverse("orders:pdf", kwargs={"pk": order.pk})
    response = test_client.get(url)

    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    # Signature PDF valide
    assert response.content[:4] == b"%PDF"
    # Taille > 10 Ko (avec QR, plus gros qu'un PDF sans QR)
    assert len(response.content) > 10_000


@pytest.mark.django_db
def test_pdf_receipt_contains_qr_data_uri_in_html(owner_with_order):
    """Verifie que le HTML pre-PDF contient bien le data URI du QR."""
    from django.template.loader import render_to_string
    _, owner, order = owner_with_order
    public_url = f"https://testserver{order.public_url}"
    qr_uri = qr_data_uri(public_url)

    html = render_to_string(
        "orders/pdf.html",
        {"order": order, "tenant": order.tenant, "qr_uri": qr_uri},
    )
    assert "qr-section" in html
    assert 'data:image/png;base64,' in html
    assert "Suivre votre commande" in html
