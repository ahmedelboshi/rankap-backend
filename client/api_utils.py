from rest_framework.response import Response
from rest_framework import status as http_status
from django.utils.translation import gettext as _


def format_error_payload(field_errors=None, message=None, code=None):
    payload = {}
    if field_errors is None:
        payload["errors"] = {"non_field_errors": [message or str(_("An error occurred"))]}
    else:
        payload["errors"] = field_errors
    if message:
        payload["message"] = str(message)
    if code:
        payload["code"] = str(code)
    return payload


def error_response(field_errors=None, message=None, code=None, status_code=http_status.HTTP_400_BAD_REQUEST):
    """Return a standardized error Response.

    - `field_errors` should be a dict mapping field names to list of messages, e.g.
      {"items": ["required"]} or serializer.errors.
    - `message` is an optional human summary.
    - `code` is an optional machine-readable code.
    """
    payload = format_error_payload(field_errors=field_errors, message=message, code=code)
    return Response(payload, status=status_code)


def validation_error_response(serializer_errors, message=None, code="validation_error", status_code=http_status.HTTP_400_BAD_REQUEST):
    return error_response(field_errors=serializer_errors, message=message or str(_("Validation error")), code=code, status_code=status_code)
