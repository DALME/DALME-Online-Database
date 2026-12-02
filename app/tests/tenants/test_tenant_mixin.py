"""Tests for TenantMixin functionality."""

import pytest

from django.db import models


@pytest.mark.django_db
def test_tenant_field_exists(factories, current_tenant):  # noqa: ARG001
    instance = factories.tenanted_models.create()
    field = instance._meta.model._meta.get_field('tenant')  # noqa: SLF001
    assert isinstance(field, models.ForeignKey)
    assert field.related_model.__name__ == 'Tenant'


@pytest.mark.django_db
def test_is_tenanted_class_attr(factories, current_tenant):  # noqa: ARG001
    instance = factories.tenanted_models.create()
    assert hasattr(instance._meta.model, 'is_tenanted')  # noqa: SLF001
    assert instance._meta.model.is_tenanted is True  # noqa: SLF001


@pytest.mark.django_db
def test_objects_and_unscoped_managers_exist(factories, current_tenant):  # noqa: ARG001
    instance = factories.tenanted_models.create()
    assert hasattr(instance._meta.model, 'objects')  # noqa: SLF001
    assert hasattr(instance._meta.model, 'unscoped')  # noqa: SLF001


def test_a_data_migration_save_does_not_fill_the_tenant(factories, monkeypatch):
    # With nothing bound, a normal save raises for the missing current tenant.
    monkeypatch.setenv('DATA_MIGRATION', '1')
    instance = factories.tenanted_models.build()

    instance.save()

    assert instance.tenant_id is None
