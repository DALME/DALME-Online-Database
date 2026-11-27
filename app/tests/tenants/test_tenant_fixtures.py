"""Test the fixture tests use to run as a tenant."""

import pytest

from django.db import connection

from app.context import get_current_tenant


def bound():
    tenant = get_current_tenant()
    return connection.schema_name, tenant._get_current_object() if tenant else None  # noqa: SLF001


@pytest.mark.django_db
def test_as_tenant_binds_the_schema_and_current_tenant_and_restores_both(as_tenant, test_tenant, other_tenant):
    before = bound()

    with as_tenant(test_tenant):
        assert bound() == (test_tenant.schema_name, test_tenant)
        with as_tenant(other_tenant):
            assert bound() == (other_tenant.schema_name, other_tenant)
        assert bound() == (test_tenant.schema_name, test_tenant)

    assert bound() == before
