"""Configure pytest for the tests.app.abstract module."""

import pytest


@pytest.fixture
def task_lists_in_two_projects(as_tenant, test_tenant, other_tenant, factories):
    """Inject one task list in each of two projects, created as each."""
    with as_tenant(test_tenant):
        ours = factories.task_lists.create()
    with as_tenant(other_tenant):
        theirs = factories.task_lists.create()
    return ours, theirs
