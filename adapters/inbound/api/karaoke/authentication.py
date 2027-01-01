import hmac
import uuid

from django.conf import settings
from django.http import Http404
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.authentication import BaseAuthentication
from rest_framework.request import Request
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.exceptions import AuthenticationFailed
from rest_framework_simplejwt.tokens import Token

from application.karaoke.queries.accounts.check_token_is_current_query import (
    CheckTokenIsCurrentQuery,
)
from application.karaoke.queries.events.check_global_ban_query import CheckGlobalBanQuery
from domain.karaoke.entities.participant_entity import ParticipantRole
from pykaraoke.composition import accounts_composition, events_composition


def refuse_out_of_date_token(username: str | None, token: Token) -> None:
    """Refuse a token whose role or version no longer matches the participant's row.

    Checked on every request, so a role change takes effect at once.
    """
    try:
        participant_id = uuid.UUID(username)
    except (TypeError, ValueError) as exc:
        raise AuthenticationFailed("This token is out of date.") from exc
    current = accounts_composition.token_is_current(
        CheckTokenIsCurrentQuery(
            participant_id=participant_id,
            role=token.get("role"),
            token_version=token.get("token_version"),
        )
    )
    if not current:
        raise AuthenticationFailed("This token is out of date.")


class AdminJWTAuthentication(JWTAuthentication):
    """JWT auth for admin routes.

    A bad signature or an expired token answers 404, so the route does not show that it exists.
    A valid token that is not an admin token, or that is out of date, answers 401: the caller is
    signed in, so the route is known to them.
    """

    def authenticate(self, request: Request):
        try:
            result = super().authenticate(request)
        except AuthenticationFailed as exc:
            raise Http404 from exc
        if result is None:
            return None
        user, token = result
        if token.get("role") != ParticipantRole.ADMIN:
            raise AuthenticationFailed("Admin role required.")
        refuse_out_of_date_token(user.username, token)
        return result


SYNC_HEADER = "X-Sync-Token"


class SyncClient:
    """The sheet's script. It is not a participant: no account, no role, no token to revoke."""

    is_authenticated = True
    is_staff = False


class SyncTokenAuthentication(BaseAuthentication):
    """The sheet's script, by the shared sync token in the `X-Sync-Token` header.

    A wrong token, or no configured token, answers 404 like a bad JWT does, so the route does not
    show that it exists. Only the routes that name this class accept it.
    """

    def authenticate(self, request: Request):
        provided = request.headers.get(SYNC_HEADER)
        if provided is None:
            return None
        configured = settings.KARAOKE_SYNC_TOKEN
        if not configured or not hmac.compare_digest(provided.encode(), configured.encode()):
            raise Http404
        return SyncClient(), None


class ParticipantJWTAuthentication(JWTAuthentication):
    """JWT auth for participant routes. A globally banned person is refused on every request.

    The access token lasts 10 minutes and cannot be revoked, so the ban is checked here, not
    only at sign-in.
    """

    def authenticate(self, request: Request):
        result = super().authenticate(request)
        if result is None:
            return None
        user, token = result
        refuse_out_of_date_token(user.username, token)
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
