from django.http import Http404
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.request import Request
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed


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


class AdminJWTAuthenticationScheme(OpenApiAuthenticationExtension):
    """Describe the admin auth in the OpenAPI schema as the same bearer JWT as the base class."""

    target_class = AdminJWTAuthentication
    name = "jwtAdminAuth"

    def get_security_definition(self, auto_schema):
        return {"type": "http", "scheme": "bearer", "bearerFormat": "JWT"}
