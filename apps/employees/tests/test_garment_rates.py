"""Tests des tarifs par type de vêtement."""

from __future__ import annotations

from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.employees.models import Employee, EmployeeGarmentRate, get_effective_rate
from apps.measurements.models import GarmentType
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Rates")
    owner = User.objects.create_user(
        email="r@r.emp", password="x", first_name="R", last_name="R",
        tenant=tenant, role=User.Role.OWNER,
    )
    emp = Employee.all_objects.create(
        tenant=tenant, first_name="Awa", last_name="Kone",
        function="couturier", salary_type="per_complete", price_per_complet=Decimal("2000"),
    )
    chemise = GarmentType.all_objects.create(tenant=tenant, name="Chemise", order=1)
    boubou = GarmentType.all_objects.create(tenant=tenant, name="Boubou", order=2)
    return tenant, owner, emp, chemise, boubou


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.mark.django_db
def test_effective_rate_fallback(ctx):
    _, _, emp, chemise, _ = ctx
    # Aucun tarif spécifique → fallback sur price_per_complet
    assert get_effective_rate(emp, chemise) == Decimal("2000")


@pytest.mark.django_db
def test_effective_rate_specific(ctx):
    _, _, emp, chemise, _ = ctx
    EmployeeGarmentRate.all_objects.create(
        tenant=emp.tenant, employee=emp, garment_type=chemise, rate=Decimal("2500"),
    )
    # Tarif spécifique → prévaut
    assert get_effective_rate(emp, chemise) == Decimal("2500")


@pytest.mark.django_db
def test_effective_rate_after_soft_delete(ctx):
    _, _, emp, chemise, _ = ctx
    rate = EmployeeGarmentRate.all_objects.create(
        tenant=emp.tenant, employee=emp, garment_type=chemise, rate=Decimal("2500"),
    )
    rate.soft_delete()
    # Après suppression, fallback
    assert get_effective_rate(emp, chemise) == Decimal("2000")


@pytest.mark.django_db
def test_view_lists_all_types(logged, ctx):
    _, _, emp, chemise, boubou = ctx
    response = logged.get(reverse("employees:rates", args=[emp.pk]))
    assert response.status_code == 200
    content = response.content.decode()
    assert "Chemise" in content
    assert "Boubou" in content


@pytest.mark.django_db
def test_view_add_rate(logged, ctx):
    _, _, emp, chemise, _ = ctx
    response = logged.post(reverse("employees:rates", args=[emp.pk]), {
        "garment_type": chemise.pk,
        "rate": "3000",
    })
    assert response.status_code == 302
    rate = EmployeeGarmentRate.all_objects.get(employee=emp, garment_type=chemise)
    assert rate.rate == Decimal("3000")


@pytest.mark.django_db
def test_view_delete_rate(logged, ctx):
    _, _, emp, chemise, _ = ctx
    rate = EmployeeGarmentRate.all_objects.create(
        tenant=emp.tenant, employee=emp, garment_type=chemise, rate=Decimal("3000"),
    )
    response = logged.post(reverse("employees:rates", args=[emp.pk]), {
        "action": "delete",
        "rate_id": rate.pk,
    })
    assert response.status_code == 302
    rate.refresh_from_db()
    assert rate.is_deleted is True


@pytest.mark.django_db
def test_view_isolated(logged, ctx):
    """Impossible d'accéder aux tarifs d'un employé d'un autre tenant."""
    from django.test import Client
    tenant2 = Tenant.objects.create(name="Autre")
    owner2 = User.objects.create_user(
        email="o2@o2.test", password="x", first_name="O2", last_name="O2",
        tenant=tenant2, role=User.Role.OWNER,
    )
    emp2 = Employee.all_objects.create(
        tenant=tenant2, first_name="X", last_name="Y",
        function="couturier", salary_type="per_complete",
    )
    c = Client()
    c.force_login(ctx[1])
    response = c.get(reverse("employees:rates", args=[emp2.pk]))
    assert response.status_code == 404

@pytest.mark.django_db
def test_view_form_present_on_get(logged, ctx):
    """Le formulaire d'ajout doit être présent avec les champs sur GET."""
    _, _, emp, _, _ = ctx
    response = logged.get(reverse("employees:rates", args=[emp.pk]))
    content = response.content.decode()
    # Le select doit avoir la classe Bootstrap
    assert 'class="form-select' in content or "form-select" in content
    # L'input numérique doit avoir la classe Bootstrap
    assert 'class="form-control' in content or "form-control" in content
    # Le select doit être présent (pas juste un placeholder vide)
    assert 'name="garment_type"' in content


@pytest.mark.django_db
def test_view_excludes_types_with_existing_rate(logged, ctx):
    """Un type ayant déjà un tarif n'apparaît pas dans le select d'ajout."""
    _, _, emp, chemise, _ = ctx
    EmployeeGarmentRate.all_objects.create(
        tenant=emp.tenant, employee=emp, garment_type=chemise, rate=Decimal("3000"),
    )
    response = logged.get(reverse("employees:rates", args=[emp.pk]))
    content = response.content.decode()
    # Chemise est dans le tableau
    assert "Chemise" in content
    # Mais pas dans les options du select d'ajout
    # (test indirect : la valeur de chemise.pk ne doit pas apparaître
    # dans une balise <option>)
    assert f'<option value="{chemise.pk}">' not in content