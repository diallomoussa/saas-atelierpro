"""Tests des vues CRUD clients."""

from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.tenants.models import Tenant


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(name="Atelier Vues")


@pytest.fixture
def owner(tenant):
    return User.objects.create_user(
        email="owner@vues.test",
        password="secret123",
        first_name="Fatou",
        last_name="Diallo",
        tenant=tenant,
        role=User.Role.OWNER,
    )


@pytest.fixture
def authenticated_client(client, owner):
    client.force_login(owner)
    return client


@pytest.mark.django_db
def test_client_list_requires_login(client):
    response = client.get(reverse("clients:list"))
    assert response.status_code == 302
    assert "/accounts/login/" in response.url


@pytest.mark.django_db
def test_client_list_accessible(authenticated_client, tenant):
    response = authenticated_client.get(reverse("clients:list"))
    assert response.status_code == 200
    assert "Aucun client" in response.content.decode()


@pytest.mark.django_db
def test_client_create(authenticated_client, tenant):
    response = authenticated_client.post(
        reverse("clients:create"),
        {
            "nom": "Diallo",
            "prenom": "Fatou",
            "telephone": "+223 70 12 34 56",
            "ville": "Bamako",
        },
    )
    assert response.status_code == 302
    # all_objects : hors cycle de requête, aucun tenant courant n'est défini
    # → on interroge sans filtre pour vérifier la création effective.
    assert Client.all_objects.count() == 1
    c = Client.all_objects.get()
    assert c.tenant == tenant
    assert c.telephone == "22370123456"

@pytest.mark.django_db
def test_client_search(authenticated_client, tenant):
    Client.objects.create(tenant=tenant, nom="Diallo", prenom="Fatou")
    Client.objects.create(tenant=tenant, nom="Traoré", prenom="Ali")
    response = authenticated_client.get(reverse("clients:list") + "?q=Diallo")
    content = response.content.decode()
    assert "Fatou Diallo" in content
    assert "Ali Traoré" not in content

@pytest.mark.django_db
def test_client_search_by_phone(authenticated_client, tenant):
    c_a = Client.objects.create(tenant=tenant, nom="A", telephone="70123456")
    c_b = Client.objects.create(tenant=tenant, nom="B", telephone="76543210")
    response = authenticated_client.get(reverse("clients:list") + "?q=7012")
    pks = [c.pk for c in response.context["clients"]]
    assert c_a.pk in pks
    assert c_b.pk not in pks

@pytest.mark.django_db
def test_client_filter_by_city(authenticated_client, tenant):
    c_a = Client.objects.create(tenant=tenant, nom="A", ville="Bamako")
    c_b = Client.objects.create(tenant=tenant, nom="B", ville="Dakar")
    response = authenticated_client.get(reverse("clients:list") + "?ville=Bamako")
    pks = [c.pk for c in response.context["clients"]]
    assert c_a.pk in pks
    assert c_b.pk not in pks

@pytest.mark.django_db
def test_client_detail(authenticated_client, tenant):
    c = Client.objects.create(tenant=tenant, nom="Détail", prenom="Test")
    response = authenticated_client.get(reverse("clients:detail", args=[c.pk]))
    assert response.status_code == 200
    assert "Test Détail" in response.content.decode()


@pytest.mark.django_db
def test_client_update(authenticated_client, tenant):
    c = Client.objects.create(tenant=tenant, nom="Ancien")
    response = authenticated_client.post(
        reverse("clients:update", args=[c.pk]),
        {"nom": "Nouveau", "prenom": "", "genre": "", "telephone": "", "whatsapp": "", "email": "", "ville": "", "adresse": "", "notes": ""},
    )
    assert response.status_code == 302
    c.refresh_from_db()
    assert c.nom == "Nouveau"


@pytest.mark.django_db
def test_client_soft_delete(authenticated_client, tenant):
    c = Client.objects.create(tenant=tenant, nom="À supprimer")
    response = authenticated_client.post(reverse("clients:delete", args=[c.pk]))
    assert response.status_code == 302
    c.refresh_from_db()
    assert c.is_deleted is True
    # Disparu de la liste
    response = authenticated_client.get(reverse("clients:list"))
    assert "À supprimer" not in response.content.decode()

@pytest.mark.django_db
def test_client_list_saas_admin_redirected_to_saas_admin_dashboard(client):
    """Un admin SaaS n'a pas d'atelier → redirection vers la console éditeur.

    Depuis l'Étape 16, le TenantRequiredMixin redirige les SaaS admins
    vers /saas-admin/dashboard/ (au lieu de /admin/ comme à l'Étape 7).
    """
    saas_admin = User.objects.create_superuser(
        email="saas@atelierpro.test",
        password="secret123",
        first_name="Super",
        last_name="Admin",
    )
    client.force_login(saas_admin)
    response = client.get(reverse("clients:list"))
    assert response.status_code == 302
    assert response.url == "/saas-admin/dashboard/"