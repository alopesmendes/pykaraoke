"""Duet requests."""

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from adapters.inbound.api.karaoke.authentication import ParticipantJWTAuthentication
from adapters.inbound.api.karaoke.mappers.duet_mapper import (
    to_duet_inbox_item_response,
    to_duet_response,
)
from adapters.inbound.api.karaoke.permissions import (
    IsPlaylistParticipant,
    participant_id_of,
)
from adapters.inbound.api.karaoke.serializers.common_serializers import ErrorSerializer
from adapters.inbound.api.karaoke.serializers.duet_serializers import (
    DuetAnswerSerializer,
    DuetInboxItemSerializer,
    DuetRequestSerializer,
)
from adapters.inbound.api.karaoke.views.common_views import NO_STORE, refusal
from adapters.inbound.api.karaoke.views.song_views import _song_refusal
from application.karaoke.commands.playlist.answer_duet_command import AnswerDuetCommand
from application.karaoke.commands.playlist.request_duet_command import RequestDuetCommand
from application.karaoke.queries.playlist.list_duet_inbox_query import ListDuetInboxQuery
from domain.karaoke.entities.duet_request_entity import DuetStatus
from domain.karaoke.exceptions.base_exceptions import KaraokeError
from pykaraoke.composition import playlist_composition


class DuetRequestsView(APIView):
    """Another singer asks to sing a song together. The owner answers on the next route."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsPlaylistParticipant]

    @extend_schema(
        operation_id="karaoke_duet_request",
        responses={
            201: DuetRequestSerializer,
            403: ErrorSerializer,
            404: ErrorSerializer,
            409: ErrorSerializer,
        },
    )
    def post(self, request: Request, event_id, song_id) -> Response:
        try:
            duet = playlist_composition.request_duet(
                RequestDuetCommand(
                    event_id=event_id,
                    song_id=song_id,
                    requester_id=participant_id_of(request),
                    now=timezone.now(),
                )
            )
        except KaraokeError as exc:
            return _song_refusal(exc)
        return Response(
            to_duet_response(duet).to_json(), status=status.HTTP_201_CREATED, headers=NO_STORE
        )


class DuetInboxView(APIView):
    """The owner of songs in this event reads the duet requests waiting for an answer."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsPlaylistParticipant]

    @extend_schema(
        operation_id="karaoke_duet_inbox",
        responses={
            200: DuetInboxItemSerializer(many=True),
            403: ErrorSerializer,
            404: ErrorSerializer,
        },
    )
    def get(self, request: Request, event_id) -> Response:
        try:
            items = playlist_composition.list_duet_inbox(
                ListDuetInboxQuery(
                    event_id=event_id,
                    owner_id=participant_id_of(request),
                    now=timezone.now(),
                )
            )
        except KaraokeError as exc:
            return refusal(exc)
        body = [to_duet_inbox_item_response(item).to_json() for item in items]
        return Response(body, headers=NO_STORE)


class DuetRequestView(APIView):
    """The owner of the song accepts or declines a duet request."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsPlaylistParticipant]

    @extend_schema(
        operation_id="karaoke_duet_answer",
        request=DuetAnswerSerializer,
        responses={200: DuetRequestSerializer, 403: ErrorSerializer, 404: ErrorSerializer},
    )
    def patch(self, request: Request, event_id, request_id) -> Response:
        serializer = DuetAnswerSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            duet = playlist_composition.answer_duet(
                AnswerDuetCommand(
                    event_id=event_id,
                    request_id=request_id,
                    owner_id=participant_id_of(request),
                    status=DuetStatus(serializer.validated_data["status"]),
                    now=timezone.now(),
                )
            )
        except KaraokeError as exc:
            return _song_refusal(exc)
        return Response(to_duet_response(duet).to_json(), headers=NO_STORE)
