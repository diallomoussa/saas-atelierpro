"""Tests des vues Employés."""

from __future__ import annotations

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.employees.models import Employee
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier V Emp")
    owner = User.objects.create_user(
        email="o@v.emp", password="x", first_name="O", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    return tenant, owner


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.mark.django_db
def test_list_requires_login(client):
    assert client.get(reverse("employees:list")).status_code == 302


@pytest.mark.django_db
def test_create_employee_monthly(logged, ctx):
    tenant, _ = ctx
    response = logged.post(reverse("employees:create"), {
        "first_name": "Awa",
        "last_name": "Traoré",
        "function": "couturier",
        "phone": "70123456",
        "address": "",
        "hire_date": "",
        "salary_type": "monthly",
        "monthly_salary": "50000",
        "price_per_complet": "",
        "is_active": "on",
        "notes": "",
    })
    assert response.status_code == 302
    e = Employee.all_objects.get(tenant=tenant, first_name="Awa")
    assert e.salary_type == Employee.SalaryType.MONTHLY
    assert e.monthly_salary == 50000


@pytest.mark.django_db
def test_create_employee_per_complete(logged, ctx):
    tenant, _ = ctx
    response = logged.post(reverse("employees:create"), {
        "first_name": "Ibrahim",
        "last_name": "Kone",
        "function": "couturier",
        "phone": "",
        "address": "",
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
    tenant, _ = ctx
    response = logged.post(reverse("employees:create"), {
        "first_name": "Test",
        "last_name": "Invalide",
        "function": "couturier",
        "phone": "",
        "address": "",
        "hire_date": "",
        "salary_type": "monthly",
        "monthly_salary": "",
        "price_per_complet": "",
        "is_active": "on",
        "notes": "",
    })
    assert response.status_code == 200  # formulaire revalidé
    assert Employee.all_objects.filter(tenant=tenant, first_name="Test").count() == 0


@pytest.mark.django_db
def test_create_employee_missing_price_rejected(logged, ctx):
    """Un employé à la pièce sans prix est refusé."""
    tenant, _ = ctx
    response = logged.post(reverse("employees:create"), {
        "first_name": "Test",
        "last_name": "Invalide",
        "function": "couturier",
        "phone": "",
        "address": "",
        "hire_date": "",
        "salary_type": "per_complete",
        "monthly_salary": "",
        "price_per_complet": "",
        "is_active": "on",
        "notes": "",
    })
    assert response.status_code == 200
    assert Employee.all_objects.filter(tenant=tenant, first_name="Test").count() == 0


@pytest.mark.django_db
def test_update_employee(logged, ctx):
    tenant, _ = ctx
    e = Employee.all_objects.create(
        tenant=tenant, first_name="Fatou", last_name="Diallo",
        function="couturier", salary_type="monthly", monthly_salary=30000,
    )
    response = logged.post(reverse("employees:update", args=[e.pk]), {
        "first_name": "Fatoumata",
        "last_name": "Diallo",
        "function": "couturier",
        "phone": "",
        "address": "",
        "hire_date": "",
        "salary_type": "monthly",
        "monthly_salary": "35000",
        "price_per_complet": "",
        "is_active": "on",
        "notes": "",
    })
    assert response.status_code == 302
    e.refresh_from_db()
    assert e.first_name == "Fatoumata"
    assert e.monthly_salary == 35000


@pytest.mark.django_db
def test_delete_employee_soft(logged, ctx):
    tenant, _ = ctx
    e = Employee.all_objects.create(tenant=tenant, first_name="X", last_name="Y")
    response = logged.post(reverse("employees:delete", args=[e.pk]))
    assert response.status_code == 302
    e.refresh_from_db()
    assert e.is_deleted is True