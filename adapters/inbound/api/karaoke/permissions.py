import uuid

from django.http import Http404
from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView


class IsAdminOr404(BasePermission):
    """Admins only. Everyone else gets 404, so the admin routes do not show they exist."""

    def has_permission(self, request: Request, _view: APIView) -> bool:
        user = request.user
        if user and user.is_authenticated and user.is_staff:
            return True
        raise Http404


class IsParticipant(BasePermission):
    """Signed-in participants. The JWT user's username is the participant's uuid."""

    def has_permission(self, request: Request, _view: APIView) -> bool:
        user = request.user
        if not (user and user.is_authenticated):
            return False
        try:
            uuid.UUID(user.username)
        except ValueError:
            return False
        return True


def participant_id_of(request: Request) -> uuid.UUID:
    return uuid.UUID(request.user.username)
