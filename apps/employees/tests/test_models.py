from __future__ import annotations

import pytest

from apps.employees.models import Employee
from apps.tenants.models import Tenant


@pytest.fixture
def tenant(db):
    return Tenant.objects.create(name="Atelier Emp")


@pytest.mark.django_db
def test_employee_full_name(tenant):
    e = Employee.objects.create(tenant=tenant, first_name="Fatou", last_name="Diallo")
    assert e.get_full_name() == "Fatou Diallo"
    assert str(e) == "Fatou Diallo"


@pytest.mark.django_db
def test_employee_default_active(tenant):
    e = Employee.objects.create(tenant=tenant, first_name="A", last_name="B")
    assert e.is_active is True
    assert e.function == Employee.Function.COUTURIER