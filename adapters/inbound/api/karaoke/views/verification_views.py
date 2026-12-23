"""Account verification: the status, a new code, the typed code, and the admin's validation.

Nothing here logs, and no answer or error message holds the contact or the code.
"""

import math
import uuid
from datetime import datetime

from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from adapters.inbound.api.karaoke.authentication import (
    AdminJWTAuthentication,
    ParticipantJWTAuthentication,
)
from adapters.inbound.api.karaoke.mappers.verification_mapper import (
    to_code_issued_response,
    to_verification_status_response,
)
from adapters.inbound.api.karaoke.permissions import IsAdminOr404, IsSignedIn, participant_id_of
from adapters.inbound.api.karaoke.serializers.common_serializers import (
    CodedErrorSerializer,
    ErrorSerializer,
)
from adapters.inbound.api.karaoke.serializers.verification_serializers import (
    CodeIssuedSerializer,
    ConfirmCodeRequestSerializer,
    IssueCodeRequestSerializer,
    VerificationStatusSerializer,
)
from adapters.inbound.api.karaoke.views.common_views import NO_STORE, refusal
from application.karaoke.commands.accounts.confirm_code_command import ConfirmCodeCommand
from application.karaoke.commands.accounts.issue_code_command import IssueCodeCommand
from application.karaoke.commands.accounts.validate_account_command import ValidateAccountCommand
from application.karaoke.queries.accounts.get_verification_status_query import (
    GetVerificationStatusQuery,
)
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.exceptions.base_exceptions import KaraokeError
from domain.karaoke.exceptions.participant_exceptions import (
    InvalidEmail,
    InvalidPhoneNumber,
    InvalidValidationCode,
    ParticipantNotFound,
)
from domain.karaoke.exceptions.verification_exceptions import (
    AlreadyVerified,
    ChannelUnavailable,
    CodeNotSent,
    CodeTooSoon,
    NoResendLeft,
    SiteLimitReached,
)
from pykaraoke.composition import verification_composition

# Each refusal: its status, the `code` the frontend reads, and a message with no personal data.
_REFUSALS = {
    InvalidEmail: (status.HTTP_400_BAD_REQUEST, "invalid_contact", _("Invalid email address")),
    InvalidPhoneNumber: (
        status.HTTP_400_BAD_REQUEST,
        "invalid_contact",
        _("Invalid phone number"),
    ),
    InvalidValidationCode: (status.HTTP_400_BAD_REQUEST, "invalid_code", _("Invalid code")),
    ChannelUnavailable: (
        status.HTTP_400_BAD_REQUEST,
        "channel_unavailable",
        _("This way of receiving a code is not available"),
    ),
    AlreadyVerified: (
        status.HTTP_409_CONFLICT,
        "already_verified",
        _("This account is already verified"),
    ),
    CodeTooSoon: (
        status.HTTP_429_TOO_MANY_REQUESTS,
        "too_many_codes",
        _("Wait a moment before asking for another code"),
    ),
    SiteLimitReached: (
        status.HTTP_429_TOO_MANY_REQUESTS,
        "too_many_codes",
        _("Too many codes were sent today. Try again later, or contact an admin"),
    ),
    NoResendLeft: (
        status.HTTP_429_TOO_MANY_REQUESTS,
        "no_resend_left",
        _("No code left to send. Contact an admin"),
    ),
    CodeNotSent: (
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "code_not_sent",
        _("The code could not be sent. Try again in a moment"),
    ),
}


def _refuse(exc: KaraokeError, now: datetime) -> Response:
    found = _REFUSALS.get(type(exc))
    if found is None:
        return refusal(exc)
    status_code, code, message = found
    headers = dict(NO_STORE)
    if isinstance(exc, CodeTooSoon):
        # Whole seconds, rounded up, so waiting that long is always enough.
        headers["Retry-After"] = str(max(1, math.ceil((exc.retry_at - now).total_seconds())))
    return Response({"detail": message, "code": code}, status=status_code, headers=headers)


class VerificationView(APIView):
    """Where the caller's verification stands, and a new code to their email address."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsSignedIn]

    @extend_schema(
        operation_id="karaoke_verification_get",
        responses={200: VerificationStatusSerializer, 401: ErrorSerializer},
    )
    def get(self, request: Request) -> Response:
        now = timezone.now()
        try:
            current = verification_composition.get_verification_status(
                GetVerificationStatusQuery(participant_id=participant_id_of(request), now=now)
            )
        except KaraokeError as exc:
            return _refuse(exc, now)
        channels = verification_composition.available_channels()
        return Response(
            to_verification_status_response(current, channels).to_json(), headers=NO_STORE
        )

    @extend_schema(
        operation_id="karaoke_verification_send",
        request=IssueCodeRequestSerializer,
        responses={
            202: CodeIssuedSerializer,
            400: CodedErrorSerializer,
            401: ErrorSerializer,
            409: CodedErrorSerializer,
            429: CodedErrorSerializer,
            503: CodedErrorSerializer,
        },
    )
    def post(self, request: Request) -> Response:
        serializer = IssueCodeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        now = timezone.now()
        try:
            issued = verification_composition.issue_code(
                IssueCodeCommand(
                    participant_id=participant_id_of(request),
                    channel=VerificationChannel(data["channel"]),
                    contact=data["contact"],
                    now=now,
                ),
                data["language"],
            )
        except KaraokeError as exc:
            return _refuse(exc, now)
        return Response(
            to_code_issued_response(issued).to_json(),
            status=status.HTTP_202_ACCEPTED,
            headers=NO_STORE,
        )


class VerificationConfirmView(APIView):
    """The code the caller typed."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsSignedIn]

    @extend_schema(
        operation_id="karaoke_verification_confirm",
        request=ConfirmCodeRequestSerializer,
        responses={
            204: None,
            400: CodedErrorSerializer,
            401: ErrorSerializer,
            409: CodedErrorSerializer,
        },
    )
    def post(self, request: Request) -> Response:
        serializer = ConfirmCodeRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        now = timezone.now()
        try:
            verification_composition.confirm_code(
                ConfirmCodeCommand(
                    participant_id=participant_id_of(request),
                    code=serializer.validated_data["code"],
                    now=now,
                )
            )
        except KaraokeError as exc:
            return _refuse(exc, now)
        return Response(status=status.HTTP_204_NO_CONTENT, headers=NO_STORE)


class AdminVerificationView(APIView):
    """Admin: verify an account without a code. Also answers 204 when it is already verified."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_verification_validate",
        request=None,
        responses={204: None, 404: ErrorSerializer},
    )
    def post(self, _request: Request, participant_id: uuid.UUID) -> Response:
        try:
            verification_composition.validate_account(
                ValidateAccountCommand(participant_id=participant_id, now=timezone.now())
            )
        except ParticipantNotFound:
            return Response(
                {"detail": _("Not found")}, status=status.HTTP_404_NOT_FOUND, headers=NO_STORE
            )
        return Response(status=status.HTTP_204_NO_CONTENT, headers=NO_STORE)
