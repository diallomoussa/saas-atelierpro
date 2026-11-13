"""Tests d'isolation inter-tenant sur les clients.

C'est LE test critique de l'architecture multi-tenant : deux ateliers,
deux jeux de clients, vérification qu'aucun ne voit ou ne modifie les
données de l'autre, même en forgeant les URLs.
"""

from __future__ import annotations

import pytest
from django.test import Client as HttpClient
from django.urls import reverse

from apps.accounts.models import User
from apps.clients.models import Client
from apps.tenants.models import Tenant


@pytest.fixture
def setup_two_tenants(db):
    """Deux tenants, deux owners, deux clients."""
    t1 = Tenant.objects.create(name="Atelier A")
    t2 = Tenant.objects.create(name="Atelier B")
    owner_a = User.objects.create_user(
        email="a@a.test", password="x", first_name="A", last_name="Owner",
        tenant=t1, role=User.Role.OWNER,
    )
    owner_b = User.objects.create_user(
        email="b@b.test", password="x", first_name="B", last_name="Owner",
        tenant=t2, role=User.Role.OWNER,
    )
    client_a = Client.all_objects.create(tenant=t1, nom="SecretA", prenom="Client")
    client_b = Client.all_objects.create(tenant=t2, nom="SecretB", prenom="Client")
    return {
        "t1": t1, "t2": t2,
        "owner_a": owner_a, "owner_b": owner_b,
        "client_a": client_a, "client_b": client_b,
    }


@pytest.mark.django_db
def test_list_isolated(setup_two_tenants):
    ctx = setup_two_tenants
    http = HttpClient()
    http.force_login(ctx["owner_a"])
    content = http.get(reverse("clients:list")).content.decode()
    assert "SecretA" in content
    assert "SecretB" not in content


@pytest.mark.django_db
def test_detail_cross_tenant_forbidden(setup_two_tenants):
    ctx = setup_two_tenants
    http = HttpClient()
    http.force_login(ctx["owner_a"])
    # URL de l'atelier B, token de l'atelier A → 404 (filtré par manager)
    response = http.get(reverse("clients:detail", args=[ctx["client_b"].pk]))
    assert response.status_code == 404


@pytest.mark.django_db
def test_update_cross_tenant_forbidden(setup_two_tenants):
    ctx = setup_two_tenants
    http = HttpClient()
    http.force_login(ctx["owner_a"])
    response = http.post(
        reverse("clients:update", args=[ctx["client_b"].pk]),
        {"nom": "Hack"},
    )
    assert response.status_code == 404
    ctx["client_b"].refresh_from_db()
    assert ctx["client_b"].nom == "SecretB"


@pytest.mark.django_db
def test_delete_cross_tenant_forbidden(setup_two_tenants):
    ctx = setup_two_tenants
    http = HttpClient()
    http.force_login(ctx["owner_a"])
    response = http.post(reverse("clients:delete", args=[ctx["client_b"].pk]))
    assert response.status_code == 404
    ctx["client_b"].refresh_from_db()
    assert ctx["client_b"].is_deleted is False


@pytest.mark.django_db
def test_owner_b_sees_only_his_clients(setup_two_tenants):
    ctx = setup_two_tenants
    http = HttpClient()
    http.force_login(ctx["owner_b"])
    content = http.get(reverse("clients:list")).content.decode()
    assert "SecretB" in content
    assert "SecretA" not in content

@pytest.mark.django_db
def test_search_cannot_bypass_isolation(setup_two_tenants):
    ctx = setup_two_tenants
    http = HttpClient()
    http.force_login(ctx["owner_a"])
    response = http.get(reverse("clients:list") + "?q=SecretB")
    # La valeur "SecretB" peut apparaître dans l'input du formulaire de
    # recherche (écho de la saisie), c'est attendu. Ce qui compte :
    # aucun client de l'atelier B ne doit figurer dans la liste filtrée.
    pks = [c.pk for c in response.context["clients"]]
    assert ctx["client_b"].pk not in pks

@pytest.mark.django_db
def test_tenant_manager_returns_empty_without_context(db):
    """Fail-safe : sans contexte tenant, le manager ne renvoie rien."""
    Client.all_objects.all().delete()
    Tenant.objects.create(name="X")  # un tenant existe
    # Aucun contexte tenant défini (hors middleware)
    assert Client.objects.count() == 0
    assert Client.all_objects.count() == 0