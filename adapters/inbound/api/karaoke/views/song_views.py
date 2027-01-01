"""Playlist and time budget. Going participants read; the owner of a song changes it."""

from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from adapters.inbound.api.karaoke.authentication import ParticipantJWTAuthentication
from adapters.inbound.api.karaoke.mappers.song_mapper import (
    to_budget_response,
    to_playlist_page_response,
    to_song_summary_response,
)
from adapters.inbound.api.karaoke.permissions import (
    IsPlaylistParticipant,
    participant_id_of,
)
from adapters.inbound.api.karaoke.serializers.common_serializers import ErrorSerializer
from adapters.inbound.api.karaoke.serializers.song_serializers import (
    BudgetSerializer,
    PlaylistPageSerializer,
    PlaylistQuerySerializer,
    SongCreateSerializer,
    SongSummarySerializer,
    SongUpdateSerializer,
)
from adapters.inbound.api.karaoke.views.common_views import NO_STORE, refusal
from application.karaoke.commands.playlist.add_song_command import AddSongCommand
from application.karaoke.commands.playlist.delete_song_command import DeleteSongCommand
from application.karaoke.commands.playlist.update_song_command import UpdateSongCommand
from application.karaoke.queries.playlist.get_budget_query import GetBudgetQuery
from application.karaoke.queries.playlist.list_playlist_query import ListPlaylistQuery
from domain.karaoke.exceptions.base_exceptions import KaraokeError
from domain.karaoke.exceptions.song_exceptions import DurationRequired, SongAlreadyAdded
from pykaraoke.composition import playlist_composition


def _song_refusal(exc: KaraokeError) -> Response:
    """Duplicates and missing lengths carry extra fields the singer's screen needs."""
    if isinstance(exc, SongAlreadyAdded):
        return Response(
            {
                "detail": _("This song is already in the playlist"),
                "song_id": exc.song_id,
            },
            status=status.HTTP_409_CONFLICT,
            headers=NO_STORE,
        )
    if isinstance(exc, DurationRequired):
        return Response(
            {
                "detail": _("The song length could not be found. Type it in seconds."),
                "code": "duration_required",
            },
            status=status.HTTP_400_BAD_REQUEST,
            headers=NO_STORE,
        )
    return refusal(exc)


class PlaylistView(APIView):
    """Everyone going reads the playlist, page by page. Going participants add songs."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsPlaylistParticipant]

    @extend_schema(
        operation_id="karaoke_playlist_list",
        parameters=[PlaylistQuerySerializer],
        responses={200: PlaylistPageSerializer, 404: ErrorSerializer},
    )
    def get(self, request: Request, event_id) -> Response:
        query = PlaylistQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        try:
            page = playlist_composition.list_playlist(
                ListPlaylistQuery(
                    event_id=event_id,
                    participant_id=participant_id_of(request),
                    now=timezone.now(),
                    page=query.validated_data["page"],
                    page_size=query.validated_data["page_size"],
                )
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(to_playlist_page_response(page).to_json(), headers=NO_STORE)

    @extend_schema(
        operation_id="karaoke_playlist_add",
        request=SongCreateSerializer,
        responses={
            201: SongSummarySerializer,
            400: ErrorSerializer,
            403: ErrorSerializer,
            409: ErrorSerializer,
        },
    )
    def post(self, request: Request, event_id) -> Response:
        serializer = SongCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            song = playlist_composition.add_song(
                AddSongCommand(
                    event_id=event_id,
                    owner_id=participant_id_of(request),
                    url=data["url"],
                    now=timezone.now(),
                    duration_seconds=data.get("duration_seconds"),
                    title=data.get("title"),
                )
            )
        except KaraokeError as exc:
            return _song_refusal(exc)
        return Response(
            to_song_summary_response(song).to_json(),
            status=status.HTTP_201_CREATED,
            headers=NO_STORE,
        )


class PlaylistBudgetView(APIView):
    """The share each singer has, and how much of it the caller has used."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsPlaylistParticipant]

    @extend_schema(
        operation_id="karaoke_playlist_budget",
        responses={200: BudgetSerializer, 404: ErrorSerializer},
    )
    def get(self, request: Request, event_id) -> Response:
        try:
            budget = playlist_composition.get_budget(
                GetBudgetQuery(
                    event_id=event_id,
                    participant_id=participant_id_of(request),
                    now=timezone.now(),
                )
            )
        except KaraokeError as exc:
            return refusal(exc)
        return Response(to_budget_response(budget).to_json(), headers=NO_STORE)


class PlaylistSongView(APIView):
    """The owner of a song changes or removes it. Anyone else gets 403."""

    authentication_classes = [ParticipantJWTAuthentication]
    permission_classes = [IsPlaylistParticipant]

    @extend_schema(
        operation_id="karaoke_playlist_song_update",
        request=SongUpdateSerializer,
        responses={
            200: SongSummarySerializer,
            403: ErrorSerializer,
            404: ErrorSerializer,
            409: ErrorSerializer,
        },
    )
    def patch(self, request: Request, event_id, song_id) -> Response:
        serializer = SongUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        try:
            song = playlist_composition.update_song(
                UpdateSongCommand(
                    event_id=event_id,
                    song_id=song_id,
                    owner_id=participant_id_of(request),
                    now=timezone.now(),
                    url=data.get("url"),
                    duration_seconds=data.get("duration_seconds"),
                    title=data.get("title"),
                )
            )
        except KaraokeError as exc:
            return _song_refusal(exc)
        return Response(to_song_summary_response(song).to_json(), headers=NO_STORE)

    @extend_schema(
        operation_id="karaoke_playlist_song_delete",
        responses={204: None, 403: ErrorSerializer, 404: ErrorSerializer},
    )
    def delete(self, request: Request, event_id, song_id) -> Response:
        try:
            playlist_composition.delete_song(
                DeleteSongCommand(
                    event_id=event_id,
                    song_id=song_id,
                    owner_id=participant_id_of(request),
                    now=timezone.now(),
                )
            )
        except KaraokeError as exc:
            return _song_refusal(exc)
        return Response(status=status.HTTP_204_NO_CONTENT, headers=NO_STORE)
