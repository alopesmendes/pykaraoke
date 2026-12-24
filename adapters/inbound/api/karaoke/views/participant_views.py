"""Who the caller is, and a participant's history."""

from drf_spectacular.utils import extend_schema
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from adapters.inbound.api.karaoke.authentication import (
    AdminJWTAuthentication,
    ParticipantJWTAuthentication,
)
from adapters.inbound.api.karaoke.mappers.participant_mapper import (
    to_admin_history_response,
    to_profile_response,
)
from adapters.inbound.api.karaoke.permissions import IsAdminOr404, IsSignedIn, participant_id_of
from adapters.inbound.api.karaoke.serializers.common_serializers import ErrorSerializer
from adapters.inbound.api.karaoke.serializers.participant_serializers import (
    HistoryEntrySerializer,
    ProfileSerializer,
)
from adapters.inbound.api.karaoke.views.common_views import NO_STORE, refusal
from application.karaoke.queries.events.get_participant_history_query import (
    GetParticipantHistoryQuery,
)
from application.karaoke.queries.events.get_profile_query import GetProfileQuery
from domain.karaoke.exceptions.base_exceptions import KaraokeError
from pykaraoke.composition import events_composition


class MeView(APIView):
    """Who the caller is. The frontend shows the name and the admin links from it.

    Open to an unverified account too: the frontend reads `is_verified` here to decide
    whether to send the person to the verification page.
    """

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsSignedIn]

    @extend_schema(
        operation_id="karaoke_me", responses={200: ProfileSerializer, 401: ErrorSerializer}
    )
    def get(self, request: Request) -> Response:
        try:
            profile = events_composition.get_profile(
                GetProfileQuery(
                    participant_id=participant_id_of(request),
                    is_staff=request.user.is_staff,
                )
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(to_profile_response(profile).to_json(), headers=NO_STORE)


class AdminHistoryView(APIView):
    """Admin: one participant's participations across events, by id."""

    authentication_classes = [AdminJWTAuthentication]
    permission_classes = [IsAdminOr404]

    @extend_schema(
        operation_id="karaoke_admin_history",
        responses={200: HistoryEntrySerializer(many=True), 404: ErrorSerializer},
    )
    def get(self, _request: Request, participant_id) -> Response:
        entries = events_composition.participant_history(
            GetParticipantHistoryQuery(participant_id=participant_id)
        )
        return Response(
            [to_admin_history_response(entry).to_json() for entry in entries],
            headers=NO_STORE,
        )
