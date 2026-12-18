"""Ban endpoints."""

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from adapters.inbound.api.karaoke.authentication import AdminJWTAuthentication
from adapters.inbound.api.karaoke.permissions import IsAdminOr404
from adapters.inbound.api.karaoke.responses.ban_responses import BanResponse
from adapters.inbound.api.karaoke.serializers.ban_serializers import BanScopeSerializer
from adapters.inbound.api.karaoke.serializers.common_serializers import ErrorSerializer
from adapters.inbound.api.karaoke.views.common_views import NO_STORE, refusal
from application.karaoke.commands.events.ban_participant_command import BanParticipantCommand
from application.karaoke.commands.events.unban_participant_command import UnbanParticipantCommand
from domain.karaoke.exceptions.base_exceptions import KaraokeError
from pykaraoke.composition import events_composition


class AdminBanView(APIView):
    """Admin: ban a participant from everything (no event_id) or from one event, and lift a ban."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_ban_create",
        request=BanScopeSerializer,
        responses={201: BanScopeSerializer, 404: ErrorSerializer, 409: ErrorSerializer},
    )
    def post(self, request: Request, participant_id) -> Response:
        serializer = BanScopeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        event_id = serializer.validated_data["event_id"]
        try:
            events_composition.ban_participant(
                BanParticipantCommand(
                    participant_id=participant_id,
                    event_id=event_id,
                    now=timezone.now(),
                )
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(
            BanResponse(participant_id=participant_id, event_id=event_id).to_json(),
            status=status.HTTP_201_CREATED,
            headers=NO_STORE,
        )

    @extend_schema(
        operation_id="karaoke_admin_ban_delete",
        parameters=[BanScopeSerializer],
        responses={204: None, 404: ErrorSerializer},
    )
    def delete(self, request: Request, participant_id) -> Response:
        serializer = BanScopeSerializer(data=request.query_params)
        serializer.is_valid(raise_exception=True)
        try:
            events_composition.unban_participant(
                UnbanParticipantCommand(
                    participant_id=participant_id,
                    event_id=serializer.validated_data["event_id"],
                )
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(status=status.HTTP_204_NO_CONTENT, headers=NO_STORE)
