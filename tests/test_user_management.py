import pytest
from decimal import Decimal

from django.core import mail
from django.test import Client as DjangoTestClient
from django.urls import reverse

from apps.accounts.models import User
from apps.tenants.models import Plan, Subscription, Tenant


@pytest.fixture
def plan_essential(db):
    return Plan.objects.create(
        name="Essentiel Test",
        slug="essentiel-user-test",
        price_monthly=Decimal("5000"),
        max_users=3,
        max_orders_per_month=None,
        max_clients=None,
    )


@pytest.fixture
def plan_unlimited(db):
    return Plan.objects.create(
        name="Pro Test",
        slug="pro-user-test",
        price_monthly=Decimal("15000"),
        max_users=None,
        max_orders_per_month=None,
        max_clients=None,
    )


@pytest.fixture
def tenant(db, plan_unlimited):
    t = Tenant.objects.create(name="Atelier User Mgmt", slug="user-mgmt-test", status="active")
    Subscription.objects.create(tenant=t, plan=plan_unlimited, status="active")
    return t


@pytest.fixture
def owner(db, tenant):
    return User.objects.create_user(
        email="owner-um@test.local",
        password="test1234",
        first_name="Owner",
        last_name="UM",
        role="owner",
        tenant=tenant,
    )


@pytest.fixture
def manager(db, tenant):
    return User.objects.create_user(
        email="mgr-um@test.local",
        password="test1234",
        first_name="Manager",
        last_name="UM",
        role="manager",
        tenant=tenant,
    )


@pytest.fixture
def couturier(db, tenant):
    return User.objects.create_user(
        email="cout-um@test.local",
        password="test1234",
        first_name="Couturier",
        last_name="UM",
        role="couturier",
        tenant=tenant,
    )


@pytest.fixture
def auth_client():
    return DjangoTestClient()


# ============================================================
# 1. Owner cree un utilisateur -> 302 + email envoye
# ============================================================
@pytest.mark.django_db
def test_owner_can_create_user(auth_client, owner, tenant):
    auth_client.force_login(owner)
    url = reverse("accounts:user_create")
    response = auth_client.post(url, {
        "email": "new-cout@test.local",
        "first_name": "Nouveau",
        "last_name": "Couturier",
        "role": "couturier",
    }, follow=False)

    assert response.status_code == 302
    assert response["Location"] == reverse("accounts:user_list")
    user = User.objects.get(email="new-cout@test.local")
    assert user.tenant == tenant
    assert user.role == "couturier"
    assert user.is_active is True
    assert user.has_usable_password() is False
    assert len(mail.outbox) == 1
    assert "new-cout@test.local" in mail.outbox[0].to


# ============================================================
# 2. Manager peut creer
# ============================================================
@pytest.mark.django_db
def test_manager_can_create_user(auth_client, manager, tenant):
    auth_client.force_login(manager)
    response = auth_client.post(reverse("accounts:user_create"), {
        "email": "mgr-new@test.local",
        "first_name": "M",
        "last_name": "N",
        "role": "caissier",
    })
    assert response.status_code == 302
    assert User.objects.filter(email="mgr-new@test.local", tenant=tenant).exists()


# ============================================================
# 3. Couturier ne peut pas creer -> redirect home
# ============================================================
@pytest.mark.django_db
def test_couturier_cannot_create_user(auth_client, couturier):
    auth_client.force_login(couturier)
    response = auth_client.get(reverse("accounts:user_create"))
    assert response.status_code == 302
    assert response["Location"] == reverse("home")


# ============================================================
# 4. Quota users atteint -> redirect /subscription/
# ============================================================
@pytest.mark.django_db
def test_quota_users_blocks_creation(auth_client, owner, tenant, plan_essential):
    # Basculer la subscription sur Essentiel (3 users max)
    sub = tenant.current_subscription
    sub.plan = plan_essential
    sub.save()

    # On a deja owner (1). On ajoute 3 users pour depasser la limite de 3.
    for i in range(3):
        User.objects.create_user(
            email=f"filler-{i}@test.local", password="x",
            first_name="F", last_name=str(i), role="readonly", tenant=tenant,
        )
    # Total = 4 users > 3

    auth_client.force_login(owner)
    response = auth_client.get(reverse("accounts:user_create"))
    assert response.status_code == 302
    assert "/subscription" in response["Location"]


# ============================================================
# 5. Email contient le lien password reset
# ============================================================
@pytest.mark.django_db
def test_invitation_email_contains_reset_link(auth_client, owner):
    auth_client.force_login(owner)
    auth_client.post(reverse("accounts:user_create"), {
        "email": "link-test@test.local",
        "first_name": "L",
        "last_name": "T",
        "role": "couturier",
    })
    assert len(mail.outbox) == 1
    body = mail.outbox[0].body
    assert "/accounts/password-reset/" in body
    assert "link-test@test.local" in mail.outbox[0].to


# ============================================================
# 6. Renvoyer invitation -> 302 + email
# ============================================================
@pytest.mark.django_db
def test_resend_invitation(auth_client, owner, tenant):
    target = User.objects.create_user(
        email="resend@test.local", password="x",
        first_name="R", last_name="S", role="couturier", tenant=tenant,
    )
    target.set_unusable_password()
    target.save()

    auth_client.force_login(owner)
    response = auth_client.post(reverse("accounts:user_invite", args=[target.pk]))
    assert response.status_code == 302
    assert len(mail.outbox) == 1
    assert "resend@test.local" in mail.outbox[0].to


# ============================================================
# 7. Desactiver un utilisateur
# ============================================================
@pytest.mark.django_db
def test_toggle_user_deactivates(auth_client, owner, tenant):
    target = User.objects.create_user(
        email="toggle@test.local", password="x",
        first_name="T", last_name="G", role="couturier", tenant=tenant,
    )
    auth_client.force_login(owner)
    response = auth_client.post(reverse("accounts:user_toggle", args=[target.pk]))
    assert response.status_code == 302
    target.refresh_from_db()
    assert target.is_active is False


# ============================================================
# 8. Owner ne peut pas se desactiver lui-meme
# ============================================================
@pytest.mark.django_db
def test_owner_cannot_deactivate_self(auth_client, owner):
    auth_client.force_login(owner)
    auth_client.post(reverse("accounts:user_toggle", args=[owner.pk]))
    owner.refresh_from_db()
    assert owner.is_active is True


# ============================================================
# 9. Email existant -> form invalide
# ============================================================
@pytest.mark.django_db
def test_create_user_email_already_exists(auth_client, owner, tenant):
    User.objects.create_user(
        email="dup@test.local", password="x",
        first_name="D", last_name="U", role="couturier", tenant=tenant,
    )
    auth_client.force_login(owner)
    response = auth_client.post(reverse("accounts:user_create"), {
        "email": "dup@test.local",
        "first_name": "X",
        "last_name": "Y",
        "role": "couturier",
    })
    # Form invalide -> reste sur la page (200)
    assert response.status_code == 200
    assert len(mail.outbox) == 0


# ============================================================
# 10. User cree sans password utilisable
# ============================================================
@pytest.mark.django_db
def test_new_user_has_unusable_password(auth_client, owner):
    auth_client.force_login(owner)
    auth_client.post(reverse("accounts:user_create"), {
        "email": "nopass@test.local",
        "first_name": "N",
        "last_name": "P",
        "role": "couturier",
    })
    user = User.objects.get(email="nopass@test.local")
    assert user.has_usable_password() is False
