import uuid

from django.http import Http404
from django.utils.translation import gettext_lazy as _
from rest_framework.exceptions import NotAuthenticated, PermissionDenied
from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from application.karaoke.queries.accounts.check_account_verified_query import (
    CheckAccountVerifiedQuery,
)
from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound
from pykaraoke.composition import verification_composition


class AccountUnverified(PermissionDenied):
    """403 whose body names the reason, so the frontend can open the verification page."""

    def __init__(self) -> None:
        super().__init__(
            detail={"detail": _("Verify your account first"), "code": "account_unverified"}
        )


class IsAdminOr404(BasePermission):
    """Admins only. A signed-in non-admin gets 401; an anonymous visitor gets 404.

    The admin routes answer 404 to someone who is not signed in, so they do not show that they
    exist. A signed-in participant already knows the routes, so they are told they are not
    allowed.
    """

    def has_permission(self, request: Request, _view: APIView) -> bool:
        user = request.user
        if user and user.is_authenticated and user.is_staff:
            return True
        if user and user.is_authenticated:
            raise NotAuthenticated()
        raise Http404


class IsSignedIn(BasePermission):
    """Signed-in participants, verified or not.

    Only `/api/me/` and the verification routes use it, so an unverified account can see who it is
    and verify itself, and nothing else. Every other participant route uses `IsParticipant`.
    """

    def has_permission(self, request: Request, _view: APIView) -> bool:
        user = request.user
        if not (user and user.is_authenticated):
            return False
        try:
            uuid.UUID(user.username)
        except ValueError:
            return False
        return True


class IsParticipant(IsSignedIn):
    """Signed-in participants with a verified account. The JWT user's username is their uuid.

    The strict check lives here, in the class every participant route already uses, so a new
    route is closed to unverified accounts unless someone names `IsSignedIn` on purpose.
    """

    def has_permission(self, request: Request, view: APIView) -> bool:
        if not super().has_permission(request, view):
            return False
        try:
            verified = verification_composition.is_verified(
                CheckAccountVerifiedQuery(participant_id=participant_id_of(request))
            )
        except ParticipantNotFound:
            return False
        if not verified:
            raise AccountUnverified()
        return True


def participant_id_of(request: Request) -> uuid.UUID:
    return uuid.UUID(request.user.username)


class IsEventParticipant(IsParticipant):
    """Participants who may open one event by its id. A guest sees only the event list.

    A guest asking for an event by id gets 404, the same answer as for an event they are not in.
    """

    def has_permission(self, request: Request, view: APIView) -> bool:
        if not super().has_permission(request, view):
            return False
        if request.auth.get("role") == ParticipantRole.GUEST:
            raise Http404
        return True


class IsLinkedParticipant(IsParticipant):
    """Participants who may open one event by its id. A guest may read it, and nothing else there.

    A guest reads the event they are linked to and their own participation. Sign-up, changes and
    the playlist stay with the sheet, so a guest's write answers 404, as for another event.
    """

    def has_permission(self, request: Request, view: APIView) -> bool:
        if not super().has_permission(request, view):
            return False
        if request.auth.get("role") == ParticipantRole.GUEST and request.method not in SAFE_METHODS:
            raise Http404
        return True


class IsPlaylistParticipant(IsParticipant):
    """Participants who use the playlist: read it, and add or change songs. Guests included.

    Duet requests are not here: a guest takes no part in duets, so they keep IsEventParticipant.
    """
