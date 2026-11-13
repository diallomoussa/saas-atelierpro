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
        "first_name": "Awa", "last_name": "Traoré", "function": "couturier",
        "phone": "70123456", "hire_date": "", "monthly_salary": "",
        "is_active": "on", "notes": "",
    })
    assert response.status_code == 302
    e = Employee.all_objects.get(tenant=tenant)
    assert e.get_full_name() == "Awa Traoré"