"""Answers 503 JSON when the database is down, instead of Django's HTML 500 page.

DRF's own handler answers the errors it knows (its API exceptions, Http404, PermissionDenied) and
returns None for anything else. Django then shows an HTML 500 page, which the frontend reads as an
unexpected error. A dropped or refused database connection is an outage the person can wait out, so
it gets its own answer: 503, `code: service_unavailable` and a Retry-After header.
"""

from django.db import OperationalError
from django.utils.translation import gettext_lazy as _
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

# A hint for well-behaved clients, not a promise: an outage can last longer.
RETRY_AFTER_SECONDS = 30


def api_exception_handler(exc: Exception, context: dict) -> Response | None:
    response = drf_exception_handler(exc, context)
    if response is not None:
        return response
    if isinstance(exc, OperationalError):
        return Response(
            {
                "detail": _("The service is unavailable. Try again in a moment"),
                "code": "service_unavailable",
            },
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
            headers={"Cache-Control": "no-store", "Retry-After": str(RETRY_AFTER_SECONDS)},
        )
    return None
