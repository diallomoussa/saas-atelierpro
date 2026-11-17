from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.employees.models import Employee
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier V Emp")
    owner = User.objects.create_user(email="o@v.emp", password="x", first_name="O", last_name="O", tenant=tenant, role=User.Role.OWNER)
    return tenant, owner


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.mark.django_db
def test_list_requires_login(client):
    assert client.get(reverse("employees:list")).status_code == 302


@pytest.mark.django_db
def test_create_employee(logged, ctx):
    tenant, _ = ctx
    response = logged.post(reverse("employees:create"), {
        "first_name": "Awa",
        "last_name": "Traoré",
        "function": "couturier",
        "phone": "70123456",
        "hire_date": "",
        "salary_type": "monthly",            # ← Ajout
        "monthly_salary": "150000",          # ← Ajout (obligatoire si monthly)
        "price_per_complet": "",
        "is_active": "on",
        "notes": "",
    })
    assert response.status_code == 302
    e = Employee.all_objects.get(tenant=tenant)
    assert e.get_full_name() == "Awa Traoré"
    assert e.salary_type == Employee.SalaryType.MONTHLY
    assert e.monthly_salary == 150000

@pytest.mark.django_db
def test_create_employee_per_complete(logged, ctx):
    """Un employé payé par complet n'a pas besoin de salaire mensuel."""
    tenant, _ = ctx
    response = logged.post(reverse("employees:create"), {
        "first_name": "Ibrahim",
        "last_name": "Coulibaly",
        "function": "couturier",
        "phone": "",
        "hire_date": "",
        "salary_type": "per_complete",
        "monthly_salary": "",
        "price_per_complet": "2500",
        "is_active": "on",
        "notes": "",
    })
    assert response.status_code == 302
    e = Employee.all_objects.get(tenant=tenant, first_name="Ibrahim")
    assert e.salary_type == Employee.SalaryType.PER_COMPLETE
    assert e.price_per_complet == 2500


@pytest.mark.django_db
def test_create_employee_missing_salary_rejected(logged, ctx):
    """Un employé mensuel sans salaire est refusé."""
    response = logged.post(reverse("employees:create"), {
        "first_name": "Test",
        "last_name": "Invalide",
        "function": "couturier",
        "salary_type": "monthly",
        "monthly_salary": "",                # ← Manquant
        "price_per_complet": "",
        "is_active": "on",
        "notes": "",
    })
    assert response.status_code == 200  # formulaire revalidé
    assert Employee.all_objects.filter(first_name="Test").count() == 0