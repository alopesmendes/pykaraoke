"""Sign-up to an event, the roster and placement."""

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from adapters.inbound.api.karaoke.authentication import (
    AdminJWTAuthentication,
    ParticipantJWTAuthentication,
)
from adapters.inbound.api.karaoke.mappers.participant_mapper import to_history_response
from adapters.inbound.api.karaoke.mappers.participation_mapper import (
    to_own_participation_response,
    to_participation_response,
    to_roster_response,
)
from adapters.inbound.api.karaoke.permissions import (
    IsAdminOr404,
    IsLinkedParticipant,
    IsParticipant,
    participant_id_of,
)
from adapters.inbound.api.karaoke.serializers.common_serializers import ErrorSerializer
from adapters.inbound.api.karaoke.serializers.participation_serializers import (
    MyParticipationSerializer,
    ParticipationChangeSerializer,
    ParticipationSerializer,
    ParticipationSignUpSerializer,
    PlacementOverrideSerializer,
    RosterSerializer,
)
from adapters.inbound.api.karaoke.views.common_views import NO_STORE, refusal
from application.karaoke.commands.events.override_placement_command import OverridePlacementCommand
from application.karaoke.commands.events.sign_up_to_event_command import SignUpToEventCommand
from application.karaoke.commands.events.update_participation_command import (
    UpdateParticipationCommand,
)
from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.queries.events.get_own_participation_query import GetOwnParticipationQuery
from application.karaoke.queries.events.get_participant_history_query import (
    GetParticipantHistoryQuery,
)
from application.karaoke.queries.events.list_event_roster_query import ListEventRosterQuery
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.exceptions.base_exceptions import KaraokeError
from pykaraoke.composition import events_composition


class OwnParticipationView(APIView):
    """Participant: sign up to an event, read own placement, change intent or invites.

    A guest may only read their own placement.
    """

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsLinkedParticipant]

    @extend_schema(
        operation_id="karaoke_participation_sign_up",
        request=ParticipationSignUpSerializer,
        responses={201: ParticipationSerializer, 404: ErrorSerializer, 409: ErrorSerializer},
    )
    def post(self, request: Request, event_id) -> Response:
        serializer = ParticipationSignUpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            participation = events_composition.sign_up_to_event(
                SignUpToEventCommand(
                    event_id=event_id,
                    participant_id=participant_id_of(request),
                    invites=serializer.validated_data["invites"],
                    now=timezone.now(),
                )
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(
            to_participation_response(participation).to_json(),
            status=status.HTTP_201_CREATED,
            headers=NO_STORE,
        )

    @extend_schema(
        operation_id="karaoke_participation_retrieve",
        responses={200: ParticipationSerializer, 404: ErrorSerializer},
    )
    def get(self, request: Request, event_id) -> Response:
        now = timezone.now()
        try:
            event = events_composition.get_open_event(GetOpenEventQuery(event_id=event_id, now=now))
            participation = events_composition.get_own_participation(
                GetOwnParticipationQuery(
                    event_id=event_id,
                    participant_id=participant_id_of(request),
                    now=now,
                )
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(
            to_own_participation_response(participation, event).to_json(), headers=NO_STORE
        )

    @extend_schema(
        operation_id="karaoke_participation_update",
        request=ParticipationChangeSerializer,
        responses={200: ParticipationSerializer, 404: ErrorSerializer, 409: ErrorSerializer},
    )
    def patch(self, request: Request, event_id) -> Response:
        serializer = ParticipationChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        intent = Intent(data["intent"]) if "intent" in data else None
        try:
            participation = events_composition.update_participation(
                UpdateParticipationCommand(
                    event_id=event_id,
                    participant_id=participant_id_of(request),
                    now=timezone.now(),
                    intent=intent,
                    invites=data.get("invites"),
                )
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(to_participation_response(participation).to_json(), headers=NO_STORE)


class MeParticipationsView(APIView):
    """The caller's own sign-ups, one per event, for the history page and the event cards."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsParticipant]

    @extend_schema(
        operation_id="karaoke_me_participations",
        responses={200: MyParticipationSerializer(many=True), 401: ErrorSerializer},
    )
    def get(self, request: Request) -> Response:
        entries = events_composition.participant_history(
            GetParticipantHistoryQuery(participant_id=participant_id_of(request))
        )
        body = [to_history_response(entry).to_json() for entry in entries]
        return Response(body, headers=NO_STORE)


class AdminRosterView(APIView):
    """Admin: each participant of an event, with invites and headcount against capacity."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_roster",
        responses={200: RosterSerializer, 404: ErrorSerializer},
    )
    def get(self, _request: Request, event_id) -> Response:
        try:
            roster = events_composition.list_event_roster(ListEventRosterQuery(event_id=event_id))
        except KaraokeError as exc:
            return refusal(exc)
        return Response(to_roster_response(roster).to_json(), headers=NO_STORE)


class AdminPlacementView(APIView):
    """Admin: set any participant's placement. The admin may exceed capacity."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_placement_update",
        request=PlacementOverrideSerializer,
        responses={200: ParticipationSerializer, 400: ErrorSerializer, 404: ErrorSerializer},
    )
    def patch(self, request: Request, event_id, participant_id) -> Response:
        serializer = PlacementOverrideSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            participation = events_composition.override_placement(
                OverridePlacementCommand(
                    event_id=event_id,
                    participant_id=participant_id,
                    placement=Placement(serializer.validated_data["placement"]),
                    now=timezone.now(),
                )
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(to_participation_response(participation).to_json(), headers=NO_STORE)
