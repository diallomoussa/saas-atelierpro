from __future__ import annotations

import pytest

from apps.accounts.models import User
from apps.saas_admin.models import AuditLog
from apps.tenants.models import Tenant


@pytest.mark.django_db
def test_audit_log_creation():
    tenant = Tenant.objects.create(name="X")
    actor = User.objects.create_superuser(email="s@s.test", password="x", first_name="S", last_name="S")
    log = AuditLog.objects.create(
        actor=actor, tenant=tenant,
        action=AuditLog.Action.TENANT_SUSPENDED, description="Test",
    )
    assert log.actor == actor
    assert log.tenant == tenant
    assert str(log).startswith("[")