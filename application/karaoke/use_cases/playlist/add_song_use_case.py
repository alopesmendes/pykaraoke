"""A singer adds a song to the playlist."""

import uuid

from application.karaoke.commands.playlist.add_song_command import AddSongCommand
from application.karaoke.ports.gateways.song_metadata_gateway import SongMetadataGateway
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.queries.playlist.get_time_share_query import GetTimeShareQuery
from application.karaoke.queries.playlist.require_singer_query import RequireSingerQuery
from application.karaoke.queries.playlist.resolve_song_details_query import ResolveSongDetailsQuery
from application.karaoke.use_cases.playlist.get_time_share_use_case import GetTimeShareUseCase
from application.karaoke.use_cases.playlist.require_singer_use_case import RequireSingerUseCase
from application.karaoke.use_cases.playlist.resolve_song_details_use_case import (
    ResolveSongDetailsUseCase,
)
from domain.karaoke.entities.song_entity import Song, SongProvider
from domain.karaoke.exceptions.song_exceptions import SongAlreadyAdded
from domain.karaoke.rules.playlist_rules import check_share_open, parse_song_url, used_seconds


class AddSongUseCase:
    def __init__(
        self,
        events: EventRepository,
        participations: ParticipationRepository,
        bans: BanRepository,
        songs: SongRepository,
        metadata: SongMetadataGateway,
    ):
        self._events = events
        self._songs = songs
        self._require_singer = RequireSingerUseCase(events, participations, bans)
        self._get_time_share = GetTimeShareUseCase(participations)
        self._resolve_song_details = ResolveSongDetailsUseCase(metadata)

    def execute(self, command: AddSongCommand) -> Song:
        """The length lookup is a network call, so it runs with no lock held.

        The checks run again under the lock before the save, so two requests at once cannot
        both add the same song.
        """
        provider, external_id = self._check(command)
        details = self._resolve_song_details.execute(
            ResolveSongDetailsQuery(
                provider=provider,
                external_id=external_id,
                duration_seconds=command.duration_seconds,
                title=command.title,
            )
        )
        self._events.lock(command.event_id)
        self._check(command)
        song = Song(
            id=uuid.uuid4(),
            event_id=command.event_id,
            owner_id=command.owner_id,
            provider=provider,
            external_id=external_id,
            url=command.url.strip(),
            title=details.title,
            duration_seconds=details.duration_seconds,
            added_at=command.now,
        )
        self._songs.add(song)
        return song

    def _check(self, command: AddSongCommand) -> tuple[SongProvider, str]:
        """Every refusal for a new song, without a lookup."""
        event = self._require_singer.execute(
            RequireSingerQuery(
                event_id=command.event_id, participant_id=command.owner_id, now=command.now
            )
        )
        provider, external_id = parse_song_url(command.url)
        existing = self._songs.find_by_external(command.event_id, provider, external_id)
        if existing is not None:
            raise SongAlreadyAdded(existing.id)
        own = self._songs.list_for_owner(command.event_id, command.owner_id)
        check_share_open(
            used=used_seconds(own, command.owner_id),
            share=self._get_time_share.execute(GetTimeShareQuery(event=event, now=command.now)),
        )
        return provider, external_id
