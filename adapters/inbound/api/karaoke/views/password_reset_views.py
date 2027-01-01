"""Password reset: a person asks and sets a new password, the admin accepts or refuses the request.

Every answer says `Cache-Control: no-store`. The request route answers 202 whether or not the pseudo
exists, is banned, or has hit a limit: the answer never shows which accounts exist.
"""

import uuid
from contextlib import suppress

from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from adapters.inbound.api.karaoke.authentication import AdminJWTAuthentication
from adapters.inbound.api.karaoke.mappers.password_reset_mapper import (
    to_pending_reset_request_response,
)
from adapters.inbound.api.karaoke.permissions import IsAdminOr404
from adapters.inbound.api.karaoke.serializers.common_serializers import (
    CodedErrorSerializer,
    ErrorSerializer,
)
from adapters.inbound.api.karaoke.serializers.password_reset_serializers import (
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    PendingResetRequestSerializer,
)
from adapters.inbound.api.karaoke.views.common_views import NO_STORE
from application.karaoke.commands.accounts.accept_password_reset_command import (
    AcceptPasswordResetCommand,
)
from application.karaoke.commands.accounts.confirm_password_reset_command import (
    ConfirmPasswordResetCommand,
)
from application.karaoke.commands.accounts.refuse_password_reset_command import (
    RefusePasswordResetCommand,
)
from application.karaoke.commands.accounts.request_password_reset_command import (
    RequestPasswordResetCommand,
)
from domain.karaoke.exceptions.participant_exceptions import InvalidEmail, InvalidParticipantData
from domain.karaoke.exceptions.password_reset_exceptions import (
    InvalidResetLink,
    ResetLinkNotSent,
    ResetLinkUnavailable,
    ResetRequestNotFound,
)
from pykaraoke.composition import password_reset_composition


class PasswordResetRequestView(APIView):
    authentication_classes: list = []
    permission_classes: list = [AllowAny]

    @extend_schema(
        operation_id="karaoke_password_reset_request",
        request=PasswordResetRequestSerializer,
        responses={202: None, 400: ErrorSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        # A malformed address gets the same 202 as a refusal: it reveals no account either.
        with suppress(InvalidEmail):
            password_reset_composition.request_password_reset(
                RequestPasswordResetCommand(
                    pseudo=data["pseudo"],
                    email=data["email"],
                    language=data["language"],
                    now=timezone.now(),
                )
            )
        return Response(status=status.HTTP_202_ACCEPTED, headers=NO_STORE)


class PasswordResetConfirmView(APIView):
    authentication_classes: list = []
    permission_classes: list = [AllowAny]

    @extend_schema(
        operation_id="karaoke_password_reset_confirm",
        request=PasswordResetConfirmSerializer,
        responses={204: None, 400: CodedErrorSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            password_reset_composition.confirm_password_reset(
                ConfirmPasswordResetCommand(
                    token=data["token"], password=data["password"], now=timezone.now()
                )
            )
        except InvalidResetLink:
            return Response(
                {
                    "detail": _("This link is invalid or has expired. Ask for a new one"),
                    "code": "invalid_token",
                },
                status=status.HTTP_400_BAD_REQUEST,
                headers=NO_STORE,
            )
        except InvalidParticipantData:
            return Response(
                {"detail": _("Invalid password"), "code": "invalid_password"},
                status=status.HTTP_400_BAD_REQUEST,
                headers=NO_STORE,
            )
        # No sign-in here: the person goes to the sign-in page.
        return Response(status=status.HTTP_204_NO_CONTENT, headers=NO_STORE)


class AdminPasswordResetRequestsView(APIView):
    """Admin: the pending requests, oldest first."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_password_reset_list",
        responses={200: PendingResetRequestSerializer(many=True), 404: ErrorSerializer},
    )
    def get(self, _request: Request) -> Response:
        results = password_reset_composition.list_pending_reset_requests()
        return Response(
            [to_pending_reset_request_response(result).to_json() for result in results],
            headers=NO_STORE,
        )


def _not_found() -> Response:
    return Response({"detail": _("Not found")}, status=status.HTTP_404_NOT_FOUND, headers=NO_STORE)


class AdminPasswordResetAcceptView(APIView):
    """Admin: accept a pending request. The link goes to the typed address, then it is deleted."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_password_reset_accept",
        request=None,
        responses={204: None, 404: ErrorSerializer, 503: CodedErrorSerializer},
    )
    def post(self, _request: Request, participant_id: uuid.UUID) -> Response:
        try:
            password_reset_composition.accept_password_reset(
                AcceptPasswordResetCommand(participant_id=participant_id, now=timezone.now())
            )
        except ResetRequestNotFound:
            return _not_found()
        except ResetLinkNotSent:
            # The request stays, so the admin can try again.
            return Response(
                {
                    "detail": _("The reset link could not be sent. Try again in a moment"),
                    "code": "link_not_sent",
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
                headers=NO_STORE,
            )
        except ResetLinkUnavailable:
            return Response(
                {"detail": _("Reset emails are off on this site"), "code": "reset_unavailable"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
                headers=NO_STORE,
            )
        return Response(status=status.HTTP_204_NO_CONTENT, headers=NO_STORE)


class AdminPasswordResetRefuseView(APIView):
    """Admin: refuse a pending request. It is deleted and nothing is sent."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_password_reset_refuse",
        request=None,
        responses={204: None, 404: ErrorSerializer},
    )
    def post(self, _request: Request, participant_id: uuid.UUID) -> Response:
        try:
            password_reset_composition.refuse_password_reset(
                RefusePasswordResetCommand(participant_id=participant_id)
            )
        except ResetRequestNotFound:
            return _not_found()
        return Response(status=status.HTTP_204_NO_CONTENT, headers=NO_STORE)
