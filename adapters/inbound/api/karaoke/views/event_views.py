"""Event endpoints."""

import uuid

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
from adapters.inbound.api.karaoke.mappers.event_mapper import (
    to_admin_event_response,
    to_event_response,
    to_open_event_response,
)
from adapters.inbound.api.karaoke.permissions import (
    IsAdminOr404,
    IsLinkedParticipant,
    IsParticipant,
)
from adapters.inbound.api.karaoke.serializers.common_serializers import ErrorSerializer
from adapters.inbound.api.karaoke.serializers.event_serializers import (
    AdminEventSerializer,
    EventCapacitySerializer,
    EventCreateSerializer,
    EventSerializer,
    OpenEventSerializer,
)
from adapters.inbound.api.karaoke.views.common_views import NO_STORE, refusal
from application.karaoke.commands.events.create_event_command import CreateEventCommand
from application.karaoke.commands.events.delete_event_command import DeleteEventCommand
from application.karaoke.commands.events.update_event_capacity_command import (
    UpdateEventCapacityCommand,
)
from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.queries.events.list_all_events_query import ListAllEventsQuery
from application.karaoke.queries.events.list_open_events_query import ListOpenEventsQuery
from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.exceptions.base_exceptions import KaraokeError
from domain.karaoke.exceptions.event_exceptions import EventStarted
from pykaraoke.composition import events_composition


class AdminEventsView(APIView):
    """Admin: list every event, closed ones flagged, or create one."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_events_create",
        request=EventCreateSerializer,
        responses={201: AdminEventSerializer, 400: ErrorSerializer, 404: ErrorSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = EventCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            event = events_composition.create_event(
                CreateEventCommand(now=timezone.now(), **serializer.validated_data)
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(
            to_event_response(event).to_json(),
            status=status.HTTP_201_CREATED,
            headers=NO_STORE,
        )

    @extend_schema(
        operation_id="karaoke_admin_events_list", responses={200: AdminEventSerializer(many=True)}
    )
    def get(self, _request: Request) -> Response:
        rows = events_composition.list_all_events(ListAllEventsQuery(now=timezone.now()))
        return Response(
            [to_admin_event_response(row).to_json() for row in rows],
            headers=NO_STORE,
        )


class ParticipantEventsView(APIView):
    """Participant: upcoming events only."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsParticipant]

    @extend_schema(
        operation_id="karaoke_events_list", responses={200: OpenEventSerializer(many=True)}
    )
    def get(self, request: Request) -> Response:
        rows = events_composition.list_open_events(
            ListOpenEventsQuery(
                now=timezone.now(),
                viewer_id=uuid.UUID(request.user.username),
                viewer_role=ParticipantRole(request.auth.get("role")),
            )
        )
        return Response([to_open_event_response(row).to_json() for row in rows], headers=NO_STORE)


class ParticipantEventView(APIView):
    """Participant: one open event. A closed one answers 404."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsLinkedParticipant]

    @extend_schema(
        operation_id="karaoke_event_retrieve",
        responses={200: OpenEventSerializer, 404: ErrorSerializer},
    )
    def get(self, request: Request, event_id) -> Response:
        try:
            row = events_composition.get_open_event_row(
                GetOpenEventQuery(
                    event_id=event_id,
                    now=timezone.now(),
                    viewer_id=uuid.UUID(request.user.username),
                    viewer_role=ParticipantRole(request.auth.get("role")),
                )
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(to_open_event_response(row).to_json(), headers=NO_STORE)


class AdminEventView(APIView):
    """Admin: change an event's capacity, or delete it before it starts."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_event_update_capacity",
        request=EventCapacitySerializer,
        responses={
            200: EventSerializer,
            400: ErrorSerializer,
            404: ErrorSerializer,
            409: ErrorSerializer,
        },
    )
    def patch(self, request: Request, event_id) -> Response:
        serializer = EventCapacitySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            event = events_composition.update_event_capacity(
                UpdateEventCapacityCommand(
                    event_id=event_id,
                    capacity=serializer.validated_data["capacity"],
                    now=timezone.now(),
                )
            )
        except EventStarted:
            # Its own code, so the roster page says the night has started, not that seats are taken.
            return Response(
                {"detail": _("The event has already started"), "code": "event_started"},
                status=status.HTTP_409_CONFLICT,
                headers=NO_STORE,
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(to_event_response(event).to_json(), headers=NO_STORE)

    @extend_schema(
        operation_id="karaoke_admin_event_delete",
        responses={204: None, 404: ErrorSerializer, 409: ErrorSerializer},
    )
    def delete(self, _request: Request, event_id) -> Response:
        try:
            events_composition.delete_event(
                DeleteEventCommand(event_id=event_id, now=timezone.now())
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(status=status.HTTP_204_NO_CONTENT, headers=NO_STORE)
