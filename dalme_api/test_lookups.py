from types import SimpleNamespace
from unittest import mock

from django.http import Http404
from django.test import RequestFactory, SimpleTestCase
from rest_framework.test import APIRequestFactory

from dalme_api.api import choices, comments, datasets
from dalme_api.serializers import attributes as attribute_serializers
from dalme_app.models import Agent, Attribute, LocaleReference, Task
from dalme_app.models import attribute as attribute_models
from dalme_app.utils.dynamic_preferences import JSONPreferenceSerializer
from dalme_app.views.scripts import Scripts


class DatasetsTestCase(SimpleTestCase):
    def retrieve(self, name):
        view = datasets.Datasets.as_view({'get': 'retrieve'})
        return view(APIRequestFactory().get('/'), pk=name)

    def test_a_known_dataset_is_returned(self):
        with mock.patch.object(datasets.Datasets, 'explore_map', return_value=['data']):
            response = self.retrieve('explore_map')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data, ['data'])

    def test_another_method_of_the_view_is_not_a_dataset(self):
        with mock.patch.object(datasets.Datasets, 'get_serializer_context', return_value=[]) as method:
            calls_before = method.call_count
            response = self.retrieve('get_serializer_context')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(method.call_count, calls_before)


class CommentsTestCase(SimpleTestCase):
    def view(self, **params):
        return comments.Comments(request=SimpleNamespace(GET=params))

    def create(self, **data):
        view = comments.Comments()
        return view.create(SimpleNamespace(data=data))

    def test_comments_are_listed_for_a_model_instance(self):
        with mock.patch.object(Task, 'objects') as manager:
            queryset = self.view(model='Task', object='7').get_queryset()

        manager.get.assert_called_once_with(pk='7')
        self.assertIs(queryset, manager.get.return_value.comments.all.return_value)

    def test_listing_accepts_only_the_name_of_a_model(self):
        with mock.patch.object(comments, 'stand_in', create=True) as stand_in:
            with self.assertRaises(Http404):
                self.view(model='stand_in', object='7').get_queryset()

        stand_in.objects.get.assert_not_called()

    def test_a_comment_is_created_on_a_model_instance(self):
        with mock.patch.object(Task, 'objects') as manager, mock.patch.object(comments.Comments, 'get_serializer') as serializer:
            serializer.return_value.data = {'body': 'Hello'}
            response = self.create(model='Task', object=7, body='Hello')

        self.assertEqual(response.status_code, 201)
        manager.get.assert_called_once_with(pk='7')
        manager.get.return_value.comments.create.assert_called_once_with(body='Hello')

    def test_creating_accepts_only_the_name_of_a_model(self):
        with mock.patch.object(comments, 'stand_in', create=True) as stand_in, mock.patch.object(comments.Comments, 'get_serializer') as serializer:
            serializer.return_value.data = {}
            response = self.create(model='stand_in', object=7, body='Hello')

        self.assertEqual(response.status_code, 400)
        stand_in.objects.get.assert_not_called()


class ChoicesTestCase(SimpleTestCase):
    def list(self, field):
        view = choices.Choices.as_view({'get': 'list'})
        return view(APIRequestFactory().get('/', {'type': 'model', 'field': field}))

    def test_the_choices_of_a_model_field_are_listed(self):
        response = self.list('Agent.type')

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.data,
            [{'name': label, 'id': value} for value, label in Agent._meta.get_field('type').choices],
        )

    def test_only_the_name_of_a_model_is_accepted(self):
        with mock.patch.object(choices, 'stand_in', create=True) as stand_in:
            stand_in._meta.get_field.return_value.choices = [(1, 'One')]
            response = self.list('stand_in.type')

        self.assertEqual(response.status_code, 400)
        stand_in._meta.get_field.assert_not_called()


class ScriptsTestCase(SimpleTestCase):
    def output(self, name):
        view = Scripts()
        view.request = RequestFactory().get('/', {'s': name})
        with mock.patch('dalme_app.views.scripts.DALMEContextMixin.get_context_data', return_value={}, create=True):
            return view.get_context_data().get('output')

    def test_a_script_on_the_menu_runs(self):
        with mock.patch('dalme_app.custom_scripts.test_expression', return_value='done') as script:
            self.assertEqual(self.output('test_expression'), 'done')

        self.assertEqual(script.call_count, 1)

    def test_a_function_that_is_not_on_the_menu_does_not_run(self):
        with mock.patch('dalme_app.custom_scripts.import_languages') as function:
            with self.assertRaises(Http404):
                self.output('import_languages')

        function.assert_not_called()


class AttributeValueTestCase(SimpleTestCase):
    def attribute(self, class_name):
        attribute = Attribute(value_JSON={'class': class_name, 'id': '7'})
        attribute._state.fields_cache['attribute_type'] = SimpleNamespace(data_type='FK-INT', short_name='locale')
        return attribute

    def test_saving_reads_the_label_of_the_object_it_points_at(self):
        attribute = self.attribute('LocaleReference')
        with mock.patch.object(LocaleReference, 'objects') as manager, mock.patch('django.db.models.Model.save'):
            manager.get.return_value = 'Marseille'
            attribute.save()

        self.assertEqual(attribute.value_STR, 'Marseille')

    def test_saving_accepts_only_the_name_of_a_model(self):
        attribute = self.attribute('stand_in')
        with mock.patch.object(attribute_models, 'stand_in', create=True) as stand_in, mock.patch('django.db.models.Model.save'):
            with self.assertRaises(LookupError):
                attribute.save()

        stand_in.objects.get.assert_not_called()

    def test_serializing_shows_the_object_it_points_at(self):
        with mock.patch.object(LocaleReference, 'objects') as manager:
            manager.get.return_value = SimpleNamespace(name='Marseille', get_url=lambda: '/locales/7')
            data = attribute_serializers.AttributeSerializer().to_representation(self.attribute('LocaleReference'))

        self.assertEqual(data['locale']['name'], 'Marseille')

    def test_serializing_accepts_only_the_name_of_a_model(self):
        with mock.patch.object(attribute_serializers, 'stand_in', create=True) as stand_in:
            stand_in.objects.get.return_value = SimpleNamespace(name='x', get_url=lambda: 'x')
            with self.assertRaises(LookupError):
                attribute_serializers.AttributeSerializer().to_representation(self.attribute('stand_in'))

        stand_in.objects.get.assert_not_called()


class JSONPreferenceTestCase(SimpleTestCase):
    def test_a_literal_is_stored_as_json(self):
        self.assertEqual(JSONPreferenceSerializer.to_db("{'a': [1, None]}"), '{"a": [1, null]}')

    def test_an_expression_is_refused(self):
        with self.assertRaises(JSONPreferenceSerializer.exception):
            JSONPreferenceSerializer.to_db('dict(a=1)')
