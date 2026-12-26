import json
import os
from django.apps import apps
from rest_framework import viewsets
from rest_framework.response import Response
from dalme_api.access_policies import ChoicesAccessPolicy


class Choices(viewsets.ViewSet):
    """ API endpoint for generating value lists for choice fields in the UI """
    permission_classes = (ChoicesAccessPolicy,)

    def list(self, request, *args, **kwargs):
        type = self.request.GET.get('type')
        field = self.request.GET.get('field')
        if type is None or field is None:
            result = {'error': 'Request has no type/field information.'}
            status = 400
        else:
            try:
                if type == 'list':
                    with open(os.path.join('dalme_app', 'config', 'value_lists', '_' + field + '.json'), 'r') as fp:
                        result = json.load(fp)
                    status = 201
                elif type == 'model':
                    para = field.split('.')
                    choices = apps.get_model('dalme_app', para[0])._meta.get_field(para[1]).choices
                    result = [{'name': label, 'id': value} for value, label in choices]
                    status = 201
            except Exception as e:
                result = {'error': 'The following error occured while trying to fetch the data: ' + str(e)}
                status = 400
        return Response(result, status)
