"""Test the preferences API and its access policy."""

from unittest import mock

import pytest
from rest_framework import status
from rest_framework.test import force_authenticate

from domain.models import Preference

from tests.factories.fakers import fake


def list_preferences(view, arf, user):
    request = arf.get('/api/preferences/')
    force_authenticate(request, user=user)
    return view.as_view({'get': 'list'})(request)


@pytest.mark.django_db
def test_preferences_list_without_preferences_is_empty(preferences_view, arf, user):
    response = list_preferences(preferences_view, arf, user)

    assert response.status_code == status.HTTP_200_OK
    assert response.data == []


@pytest.mark.django_db
def test_preferences_list_returns_only_the_users_own(preferences_view, preference_key, arf, user, factories):
    other = factories.users.create()
    Preference.objects.filter(user=other, key=preference_key).update(data=fake.uuid4())

    response = list_preferences(preferences_view, arf, user)

    assert response.status_code == status.HTTP_200_OK
    assert [(item['name'], item['value']) for item in response.data] == [
        (preference_key.name, preference_key.default),
    ]


@pytest.mark.django_db
@pytest.mark.parametrize(('method', 'action'), [('put', 'update'), ('patch', 'partial_update')])
def test_preferences_update_changes_the_users_own_preference(
    preferences_view, preference_key, arf, user, method, action
):
    value = fake.uuid4()
    request = getattr(arf, method)(f'/api/preferences/{preference_key.name}/', {'value': value}, format='json')
    force_authenticate(request, user=user)

    response = preferences_view.as_view({method: action}, detail=True)(request, pk=preference_key.name)

    assert response.status_code == status.HTTP_200_OK
    assert Preference.objects.get(user=user, key=preference_key).data == value


@pytest.mark.django_db
@pytest.mark.parametrize(('method', 'action'), [('put', 'update'), ('patch', 'partial_update')])
def test_preferences_update_refuses_another_users_preference(
    preferences_view, preference_key, arf, user, factories, method, action
):
    other = factories.users.create()
    theirs = Preference.objects.get(user=other, key=preference_key)
    request = getattr(arf, method)(f'/api/preferences/{preference_key.name}/', {'value': fake.uuid4()}, format='json')
    force_authenticate(request, user=user)

    with mock.patch.object(preferences_view, 'get_object', return_value=theirs):
        response = preferences_view.as_view({method: action}, detail=True)(request, pk=preference_key.name)

    assert response.status_code == status.HTTP_403_FORBIDDEN
    theirs.refresh_from_db()
    assert theirs.data == preference_key.default
