from django.db import IntegrityError
from django.db.models.deletion import ProtectedError
from rest_framework.response import Response
from rest_framework.views import exception_handler


def api_exception_handler(exc, context):
    if isinstance(exc, ProtectedError):
        return Response({'detail': 'Объект используется в других записях.'}, status=409)
    if isinstance(exc, IntegrityError):
        return Response({'detail': 'Нарушена уникальность или ограничение данных.'}, status=400)
    return exception_handler(exc, context)
