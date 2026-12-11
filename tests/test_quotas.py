import pytest
from decimal import Decimal

from django.test import Client as DjangoTestClient
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.orders.models import Order
from apps.tenants.models import Plan, Subscription, Tenant
from apps.tenants.services import check_quota


@pytest.fixture
def plan_essential(db):
    return Plan.objects.create(
        name="Essentiel Test",
        slug="essentiel-test",
        price_monthly=Decimal("5000"),
        max_users=2,
        max_orders_per_month=2,
        max_clients=2,
    )


@pytest.fixture
def plan_unlimited(db):
    return Plan.objects.create(
        name="Illimite Test",
        slug="illimite-test",
        price_monthly=Decimal("50000"),
        max_users=None,
        max_orders_per_month=None,
        max_clients=None,
    )


@pytest.fixture
def tenant_essential(db, plan_essential):
    tenant = Tenant.objects.create(name="Atelier Quota", slug="test-quota", status="active")
    Subscription.objects.create(tenant=tenant, plan=plan_essential, status="active")
    return tenant


@pytest.fixture
def owner(db, tenant_essential):
    return User.objects.create_user(
        email="owner-quota@test.local",
        password="test1234",
        first_name="Owner",
        last_name="Quota",
        role="owner",
        tenant=tenant_essential,
    )


# --- Tests unitaires check_quota ---

@pytest.mark.django_db
def test_check_quota_allows_under_limit(tenant_essential):
    allowed, msg = check_quota(tenant_essential, "users")
    assert allowed is True
    assert msg == ""


@pytest.mark.django_db
def test_check_quota_users_blocks_at_limit(tenant_essential):
    # Limite = 2. On en cree 2 (dont owner deja compte ou pas)
    for i in range(2):
        User.objects.create_user(
            email=f"u{i}-quota@test.local",
            password="x",
            first_name="U",
            last_name=str(i),
            role="owner",
            tenant=tenant_essential,
        )
    allowed, msg = check_quota(tenant_essential, "users")
    assert allowed is False
    assert "2" in msg
    assert "Essentiel Test" in msg


@pytest.mark.django_db
def test_check_quota_orders_blocks_at_limit(tenant_essential):
    client_obj = Client.objects.create(
        tenant=tenant_essential, prenom="A", nom="B"
    )
    for i in range(2):
        Order.objects.create(
            tenant=tenant_essential,
            client=client_obj,
            reference=f"Q-{i}",
        )
    allowed, msg = check_quota(tenant_essential, "orders")
    assert allowed is False
    assert "2" in msg


@pytest.mark.django_db
def test_check_quota_clients_blocks_at_limit(tenant_essential):
    for i in range(2):
        Client.objects.create(tenant=tenant_essential, prenom=f"A{i}", nom="B")
    allowed, msg = check_quota(tenant_essential, "clients")
    assert allowed is False


@pytest.mark.django_db
def test_check_quota_unlimited_when_none(tenant_essential, plan_unlimited):
    # On change le plan de la subscription courante
    sub = tenant_essential.current_subscription
    sub.plan = plan_unlimited
    sub.save()
    tenant_essential.refresh_from_db()
    for i in range(100):
        User.objects.create_user(
            email=f"u{i}-unlim@test.local",
            password="x",
            first_name="U",
            last_name=str(i),
            role="owner",
            tenant=tenant_essential,
        )
    allowed, msg = check_quota(tenant_essential, "users")
    assert allowed is True


@pytest.mark.django_db
def test_check_quota_allows_without_subscription(db):
    """Pas de subscription = autorise (SubscriptionMiddleware gere l'acces)."""
    tenant = Tenant.objects.create(name="No Sub", slug="no-sub", status="active")
    allowed, msg = check_quota(tenant, "users")
    assert allowed is True
    assert msg == ""


# --- Tests integration via vue ---

@pytest.mark.django_db
def test_order_create_view_redirects_when_quota_reached(tenant_essential, owner):
    client_obj = Client.objects.create(
        tenant=tenant_essential, prenom="X", nom="Y"
    )
    for i in range(2):
        Order.objects.create(
            tenant=tenant_essential, client=client_obj, reference=f"Q-{i}"
        )

    test_client = DjangoTestClient()
    test_client.force_login(owner)
    url = reverse("orders:create")
    response = test_client.get(url, follow=False)

    assert response.status_code == 302
    assert "/subscription" in response["Location"]


@pytest.mark.django_db
def test_client_create_view_redirects_when_quota_reached(tenant_essential, owner):
    for i in range(2):
        Client.objects.create(tenant=tenant_essential, prenom=f"X{i}", nom="Y")

    test_client = DjangoTestClient()
    test_client.force_login(owner)
    url = reverse("clients:create")
    response = test_client.get(url, follow=False)

    assert response.status_code == 302
    assert "/subscription" in response["Location"]
