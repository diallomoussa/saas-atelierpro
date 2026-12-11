import pytest
from decimal import Decimal

from django.test import Client as DjangoTestClient
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.orders.models import Order
from apps.tenants.models import Tenant


@pytest.fixture
def owner_with_order(db):
    tenant = Tenant.objects.create(name="Atelier Integration", slug="integ-test", status="active")
    ts = tenant.tenant_settings
    ts.phone = "+223 70 12 34 56"
    ts.save()

    owner = User.objects.create_user(
        email="owner-integ@test.local",
        password="test1234",
        first_name="Owner",
        last_name="Integ",
        role="owner",
        tenant=tenant,
    )

    client_obj = Client.objects.create(
        tenant=tenant,
        prenom="Awa",
        nom="Traore",
        whatsapp="+223 76 00 00 00",
    )

    order = Order.objects.create(
        tenant=tenant,
        client=client_obj,
        reference="CMD-INTEG-001",
        total_amount=Decimal("45000"),
    )

    return tenant, owner, order


@pytest.mark.django_db
def test_order_detail_renders_whatsapp_buttons(owner_with_order):
    _, owner, order = owner_with_order
    test_client = DjangoTestClient()
    test_client.force_login(owner)

    url = reverse("orders:detail", kwargs={"pk": order.pk})
    response = test_client.get(url)

    assert response.status_code == 200
    html = response.content.decode("utf-8")
    assert "wa.me/223" in html
    assert "Rappel solde" in html


@pytest.mark.django_db
def test_order_detail_does_not_render_whatsapp_if_no_phone(owner_with_order):
    _, owner, order = owner_with_order
    order.client.whatsapp = ""
    order.client.save()

    test_client = DjangoTestClient()
    test_client.force_login(owner)

    url = reverse("orders:detail", kwargs={"pk": order.pk})
    response = test_client.get(url)

    assert response.status_code == 200
    html = response.content.decode("utf-8")
    # Le partial ne doit pas s'afficher du tout
    assert "Pr\u00e9venir pr\u00eat" not in html
