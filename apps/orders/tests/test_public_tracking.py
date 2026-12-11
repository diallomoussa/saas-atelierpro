import uuid
import pytest
from django.urls import reverse

from apps.clients.models import Client
from apps.orders.models import Order
from apps.tenants.models import Tenant, TenantSettings


@pytest.fixture
def tenant_with_order(db):
    tenant = Tenant.objects.create(name="Atelier Pilote", slug="atelier-pilote-test", status="active")
    TenantSettings.objects.update_or_create(
        tenant=tenant,
        defaults={"phone": "+223 70 12 34 56"},
    )
    client_obj = Client.objects.create(tenant=tenant, prenom="Fatou", nom="Diallo")
    order = Order.objects.create(
        tenant=tenant,
        client=client_obj,
        reference="CMD-TEST-001",
        total_amount=50000,
    )
    return tenant, order


@pytest.mark.django_db
def test_public_tracking_returns_200(client, tenant_with_order):
    _, order = tenant_with_order
    url = reverse("public_order_tracking", kwargs={"token": str(order.public_token)})
    response = client.get(url)
    assert response.status_code == 200


@pytest.mark.django_db
def test_public_tracking_no_auth_required(client, tenant_with_order):
    _, order = tenant_with_order
    url = reverse("public_order_tracking", kwargs={"token": str(order.public_token)})
    response = client.get(url)
    assert response.status_code == 200
    assert b"CMD-TEST-001" in response.content


@pytest.mark.django_db
def test_public_tracking_invalid_token_returns_404(client):
    url = reverse("public_order_tracking", kwargs={"token": str(uuid.uuid4())})
    response = client.get(url)
    assert response.status_code == 404


@pytest.mark.django_db
def test_public_tracking_deleted_order_returns_404(client, tenant_with_order):
    _, order = tenant_with_order
    order.is_deleted = True
    order.save()
    url = reverse("public_order_tracking", kwargs={"token": str(order.public_token)})
    response = client.get(url)
    assert response.status_code == 404


@pytest.mark.django_db
def test_public_tracking_shows_tenant_name_and_whatsapp(client, tenant_with_order):
    _, order = tenant_with_order
    url = reverse("public_order_tracking", kwargs={"token": str(order.public_token)})
    response = client.get(url)
    assert b"Atelier Pilote" in response.content
    # Le numéro a été normalisé : wa.me/22370123456
    assert b"wa.me/223" in response.content


@pytest.mark.django_db
def test_public_url_property_matches_reverse(tenant_with_order):
    _, order = tenant_with_order
    expected = reverse("public_order_tracking", kwargs={"token": str(order.public_token)})
    assert order.public_url == expected
