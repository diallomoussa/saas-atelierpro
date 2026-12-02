"""Tests des vues de paie."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest
from django.urls import reverse

from apps.accounts.models import User
from apps.employees.models import Employee, PayrollPeriod
from apps.tenants.models import Tenant


@pytest.fixture
def ctx(db):
    tenant = Tenant.objects.create(name="Atelier Paie Vues")
    owner = User.objects.create_user(
        email="v@v.fr", password="x", first_name="V", last_name="O",
        tenant=tenant, role=User.Role.OWNER,
    )
    couturier_user = User.objects.create_user(
        email="c@c.fr", password="x", first_name="C", last_name="C",
        tenant=tenant, role=User.Role.COUTURIER,
    )
    emp = Employee.all_objects.create(
        tenant=tenant, first_name="Awa", last_name="Kone",
        salary_type="monthly", monthly_salary=Decimal("50000"),
    )
    period = PayrollPeriod.all_objects.create(
        tenant=tenant, label="Novembre 2026",
        start_date=date(2026, 11, 1), end_date=date(2026, 11, 30),
    )
    return tenant, owner, couturier_user, emp, period


@pytest.fixture
def logged(client, ctx):
    client.force_login(ctx[1])
    return client


@pytest.mark.django_db
def test_list_requires_login(client):
    assert client.get(reverse("employees:payroll_list")).status_code == 302


@pytest.mark.django_db
def test_list_denied_to_couturier(client, ctx):
    _, _, couturier, _, _ = ctx
    client.force_login(couturier)
    response = client.get(reverse("employees:payroll_list"))
    assert response.status_code == 403


@pytest.mark.django_db
def test_list_accessible(logged, ctx):
    response = logged.get(reverse("employees:payroll_list"))
    assert response.status_code == 200
    assert "Novembre 2026" in response.content.decode()


@pytest.mark.django_db
def test_create_period(logged, ctx):
    tenant, _, _, _, _ = ctx
    response = logged.post(reverse("employees:payroll_create"), {
        "label": "Décembre 2026",
        "start_date": "2026-12-01",
        "end_date": "2026-12-31",
    })
    assert response.status_code == 302
    assert PayrollPeriod.all_objects.filter(tenant=tenant, label="Décembre 2026").exists()


@pytest.mark.django_db
def test_detail_preview(logged, ctx):
    _, _, _, _, period = ctx
    response = logged.get(reverse("employees:payroll_detail", args=[period.pk]))
    assert response.status_code == 200
    assert "Aperçu" in response.content.decode() or "aperçu" in response.content.decode()

@pytest.mark.django_db
def test_close_period(logged, ctx):
    from apps.employees.models import PayrollLine

    _, _, _, _, period = ctx
    response = logged.post(reverse("employees:payroll_close", args=[period.pk]))
    assert response.status_code == 302
    period.refresh_from_db()
    assert period.is_closed is True
    # ✱ Même piège : `period.lines` utilise TenantManager → vide hors contexte.
    assert PayrollLine.all_objects.filter(period=period).count() == 1


@pytest.mark.django_db
def test_pdf_accessible(logged, ctx):
    _, _, _, _, period = ctx
    response = logged.get(reverse("employees:payroll_pdf", args=[period.pk]))
    assert response.status_code == 200
    assert response["Content-Type"] == "application/pdf"
    assert response.content[:4] == b"%PDF"


@pytest.mark.django_db
def test_history_accessible(logged, ctx):
    _, _, _, emp, _ = ctx
    response = logged.get(reverse("employees:payroll_history", args=[emp.pk]))
    assert response.status_code == 200


@pytest.mark.django_db
def test_isolation_between_tenants(client, ctx):
    from django.test import Client
    from apps.employees.models import PayrollPeriod
    tenant2 = Tenant.objects.create(name="Autre")
    owner2 = User.objects.create_user(
        email="o2@o2.fr", password="x", first_name="O2", last_name="O2",
        tenant=tenant2, role=User.Role.OWNER,
    )
    period2 = PayrollPeriod.all_objects.create(
        tenant=tenant2, label="Autre période",
        start_date=date(2026, 12, 1), end_date=date(2026, 12, 31),
    )
    c = Client()
    c.force_login(ctx[1])
    response = c.get(reverse("employees:payroll_detail", args=[period2.pk]))
    assert response.status_code == 404