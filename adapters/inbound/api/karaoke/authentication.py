import uuid

from django.http import Http404
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.request import Request
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed

from application.karaoke.queries.events.check_global_ban_query import CheckGlobalBanQuery
from pykaraoke.composition import events_composition


class AdminJWTAuthentication(JWTAuthentication):
    """JWT auth for admin routes, where a bad token answers 404 instead of 401.

    A 401 for an expired or invalid token would show that the admin route exists. Every other
    caller already gets 404 from IsAdminOr404.
    """

    def authenticate(self, request: Request):
        try:
            return super().authenticate(request)
        except AuthenticationFailed as exc:
            raise Http404 from exc


class ParticipantJWTAuthentication(JWTAuthentication):
    """JWT auth for participant routes. A globally banned person is refused on every request.

    The access token lasts 10 minutes and cannot be revoked, so the ban is checked here, not
    only at sign-in.
    """

    def authenticate(self, request: Request):
        result = super().authenticate(request)
        if result is None:
            return None
        user, _token = result
        if events_composition.is_globally_banned(
            CheckGlobalBanQuery(participant_id=uuid.UUID(user.username))
        ):
            raise AuthenticationFailed("This account is banned.")
        return result


class ParticipantJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = ParticipantJWTAuthentication
    name = "jwtAuth"

    def get_security_definition(self, _auto_schema):
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}


class AdminJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    """Describe the admin auth in the OpenAPI schema as the same bearer JWT as the base class."""

    target_class = AdminJWTAuthentication
    name = "jwtAdminAuth"

    def get_security_definition(self, _auto_schema):
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
