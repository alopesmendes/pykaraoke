from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from domain.karaoke.entities import Intent, Placement
from domain.karaoke.exceptions import (
    AlreadyBanned,
    AlreadySignedUp,
    BannedFromEvent,
    BanNotFound,
    EventClosed,
    EventNotFound,
    EventStarted,
    InvalidCredentials,
    InvalidEvent,
    InvalidInvites,
    InvalidParticipantData,
    InviteOverflow,
    KaraokeError,
    ParticipationNotFound,
    PseudoTaken,
)
from interface.api.karaoke.authentication import (
    AdminJWTAuthentication,
    ParticipantJWTAuthentication,
)
from interface.api.karaoke.permissions import IsAdminOr404, IsParticipant, participant_id_of
from interface.api.karaoke.serializers import (
    AdminEventSerializer,
    BanScopeSerializer,
    ErrorSerializer,
    EventCreateSerializer,
    EventSerializer,
    HistoryEntrySerializer,
    ParticipationChangeSerializer,
    ParticipationSerializer,
    ParticipationSignUpSerializer,
    PlacementOverrideSerializer,
    RosterSerializer,
    SignInRequestSerializer,
    SignUpRequestSerializer,
    SignUpResponseSerializer,
    TokenPairSerializer,
)
from pykaraoke import composition

NO_STORE = {"Cache-Control": "no-store"}


class SignUpView(APIView):
    authentication_classes: list = []
    permission_classes: list = [AllowAny]

    @extend_schema(
        request=SignUpRequestSerializer,
        responses={201: SignUpResponseSerializer, 400: ErrorSerializer, 409: ErrorSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = SignUpRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = composition.sign_up(**serializer.validated_data)
        except InvalidParticipantData:
            return Response(
                {"detail": _("Invalid fullname, pseudo or password")},
                status=status.HTTP_400_BAD_REQUEST,
            )
        except PseudoTaken:
            return Response(
                {"detail": _("That pseudo is already taken")},
                status=status.HTTP_409_CONFLICT,
            )
        body = {
            "participant_id": result.participant.id,
            "pseudo": result.participant.pseudo,
            "access_token": result.tokens.access_token,
            "refresh_token": result.tokens.refresh_token,
        }
        return Response(body, status=status.HTTP_201_CREATED, headers=NO_STORE)


class SignInView(APIView):
    authentication_classes: list = []
    permission_classes: list = [AllowAny]

    @extend_schema(
        request=SignInRequestSerializer,
        responses={200: TokenPairSerializer, 401: ErrorSerializer},
    )
    def post(self, request: Request) -> Response:
        serializer = SignInRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            result = composition.sign_in(**serializer.validated_data)
        except InvalidCredentials:
            return Response(
                {"detail": _("Invalid credentials")},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        body = {
            "access_token": result.access_token,
            "refresh_token": result.refresh_token,
        }
        return Response(body, headers=NO_STORE)


# ---------------------------------------------------------------------------
# Events and participation. Views parse, call one composition function and render.
# ---------------------------------------------------------------------------


def _refusal(exc: KaraokeError) -> Response:
    """Turn a domain refusal into the status and message the API promises."""
    status_code, message = {
        EventNotFound: (status.HTTP_404_NOT_FOUND, _("Not found")),
        EventClosed: (status.HTTP_404_NOT_FOUND, _("Not found")),
        ParticipationNotFound: (status.HTTP_404_NOT_FOUND, _("Not found")),
        AlreadySignedUp: (status.HTTP_409_CONFLICT, _("You already signed up to this event")),
        InviteOverflow: (status.HTTP_409_CONFLICT, _("Not enough places left for these invites")),
        InvalidInvites: (status.HTTP_400_BAD_REQUEST, _("Invites cannot be negative")),
        InvalidEvent: (status.HTTP_400_BAD_REQUEST, _("Invalid event details")),
        EventStarted: (status.HTTP_409_CONFLICT, _("The event has already started")),
        BannedFromEvent: (status.HTTP_403_FORBIDDEN, _("You cannot sign up to this event")),
        AlreadyBanned: (status.HTTP_409_CONFLICT, _("This participant is already banned")),
        BanNotFound: (status.HTTP_404_NOT_FOUND, _("Not found")),
    }.get(type(exc), (status.HTTP_400_BAD_REQUEST, _("Invalid request")))
    return Response({"detail": message}, status=status_code, headers=NO_STORE)


def _event_body(event, *, is_closed=None) -> dict:
    body = {
        "id": event.id,
        "title": event.title,
        "place": event.place,
        "starts_at": event.starts_at,
        "capacity": event.capacity,
        "signup_deadline": event.signup_deadline,
    }
    if is_closed is not None:
        body["is_closed"] = is_closed
    return body


def _participation_body(participation, *, event=None) -> dict:
    body = {
        "event_id": participation.event_id,
        "intent": participation.intent.value,
        "placement": participation.placement.value,
        "invites": participation.invites,
        "signed_up_at": participation.signed_up_at,
    }
    if event is not None:
        body["place"] = event.place
        body["starts_at"] = event.starts_at
    return body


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
            event = composition.create_event(**serializer.validated_data)
        except KaraokeError as exc:
            return _refusal(exc)
        return Response(
            _event_body(event),
            status=status.HTTP_201_CREATED,
            headers=NO_STORE,
        )

    @extend_schema(
        operation_id="karaoke_admin_events_list", responses={200: AdminEventSerializer(many=True)}
    )
    def get(self, request: Request) -> Response:
        rows = composition.list_all_events(now=timezone.now())
        return Response(
            [_event_body(row.event, is_closed=row.is_closed) for row in rows], headers=NO_STORE
        )


class ParticipantEventsView(APIView):
    """Participant: upcoming events only."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsParticipant]

    @extend_schema(operation_id="karaoke_events_list", responses={200: EventSerializer(many=True)})
    def get(self, request: Request) -> Response:
        events = composition.list_open_events(now=timezone.now())
        return Response([_event_body(e) for e in events], headers=NO_STORE)


class ParticipantEventView(APIView):
    """Participant: one open event. A closed one answers 404."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsParticipant]

    @extend_schema(
        operation_id="karaoke_event_retrieve",
        responses={200: EventSerializer, 404: ErrorSerializer},
    )
    def get(self, request: Request, event_id) -> Response:
        try:
            event = composition.get_open_event(event_id=event_id, now=timezone.now())
        except KaraokeError as exc:
            return _refusal(exc)
        return Response(_event_body(event), headers=NO_STORE)


class OwnParticipationView(APIView):
    """Participant: sign up to an event, read own placement, change intent or invites."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsParticipant]

    @extend_schema(
        operation_id="karaoke_participation_sign_up",
        request=ParticipationSignUpSerializer,
        responses={201: ParticipationSerializer, 404: ErrorSerializer, 409: ErrorSerializer},
    )
    def post(self, request: Request, event_id) -> Response:
        serializer = ParticipationSignUpSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            participation = composition.sign_up_to_event(
                event_id=event_id,
                participant_id=participant_id_of(request),
                invites=serializer.validated_data["invites"],
                now=timezone.now(),
            )
        except KaraokeError as exc:
            return _refusal(exc)
        return Response(
            _participation_body(participation), status=status.HTTP_201_CREATED, headers=NO_STORE
        )

    @extend_schema(
        operation_id="karaoke_participation_retrieve",
        responses={200: ParticipationSerializer, 404: ErrorSerializer},
    )
    def get(self, request: Request, event_id) -> Response:
        now = timezone.now()
        try:
            event = composition.get_open_event(event_id=event_id, now=now)
            participation = composition.get_own_participation(
                event_id=event_id,
                participant_id=participant_id_of(request),
                now=now,
            )
        except KaraokeError as exc:
            return _refusal(exc)
        return Response(_participation_body(participation, event=event), headers=NO_STORE)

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
            participation = composition.update_participation(
                event_id=event_id,
                participant_id=participant_id_of(request),
                now=timezone.now(),
                intent=intent,
                invites=data.get("invites"),
            )
        except KaraokeError as exc:
            return _refusal(exc)
        return Response(_participation_body(participation), headers=NO_STORE)


class AdminRosterView(APIView):
    """Admin: each participant of an event, with invites and headcount against capacity."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_roster",
        responses={200: RosterSerializer, 404: ErrorSerializer},
    )
    def get(self, request: Request, event_id) -> Response:
        try:
            roster = composition.list_event_roster(event_id=event_id)
        except KaraokeError as exc:
            return _refusal(exc)
        return Response(
            {
                "capacity": roster.capacity,
                "seats_taken": roster.seats_taken,
                "rows": [
                    {
                        "participant_id": row.participant_id,
                        "pseudo": row.pseudo,
                        "fullname": row.fullname,
                        "intent": row.intent.value,
                        "placement": row.placement.value,
                        "invites": row.invites,
                        "signed_up_at": row.signed_up_at,
                    }
                    for row in roster.rows
                ],
            },
            headers=NO_STORE,
        )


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
            participation = composition.override_placement(
                event_id=event_id,
                participant_id=participant_id,
                placement=Placement(serializer.validated_data["placement"]),
            )
        except KaraokeError as exc:
            return _refusal(exc)
        return Response(_participation_body(participation), headers=NO_STORE)


class AdminHistoryView(APIView):
    """Admin: one participant's participations across events, by id."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_history",
        responses={200: HistoryEntrySerializer(many=True), 404: ErrorSerializer},
    )
    def get(self, request: Request, participant_id) -> Response:
        entries = composition.participant_history(participant_id=participant_id)
        return Response(
            [
                {
                    "event_id": entry.event_id,
                    "title": entry.title,
                    "place": entry.place,
                    "starts_at": entry.starts_at,
                    "intent": entry.intent.value,
                    "placement": entry.placement.value,
                    "invites": entry.invites,
                }
                for entry in entries
            ],
            headers=NO_STORE,
        )


class AdminEventView(APIView):
    """Admin: delete an event before it starts. Its participations and bans go with it."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_event_delete",
        responses={204: None, 404: ErrorSerializer, 409: ErrorSerializer},
    )
    def delete(self, request: Request, event_id) -> Response:
        try:
            composition.delete_event(event_id=event_id, now=timezone.now())
        except KaraokeError as exc:
            return _refusal(exc)
        return Response(status=status.HTTP_204_NO_CONTENT, headers=NO_STORE)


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
            composition.ban_participant(
                participant_id=participant_id,
                event_id=event_id,
                now=timezone.now(),
            )
        except KaraokeError as exc:
            return _refusal(exc)
        return Response(
            {"participant_id": participant_id, "event_id": event_id},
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
            composition.unban_participant(
                participant_id=participant_id,
                event_id=serializer.validated_data["event_id"],
            )
        except KaraokeError as exc:
            return _refusal(exc)
        return Response(status=status.HTTP_204_NO_CONTENT, headers=NO_STORE)
