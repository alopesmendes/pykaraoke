"""A singer adds a song to the playlist."""

import uuid
from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.gateways.song_metadata_gateway import SongMetadataGateway
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.playlist.playlist_checks import (
    require_singer,
    share_of,
    song_details,
)
from domain.karaoke.entities.song_entity import Song, SongProvider
from domain.karaoke.exceptions.song_exceptions import SongAlreadyAdded
from domain.karaoke.rules.playlist_rules import check_share_open, parse_song_url, used_seconds


@dataclass(frozen=True)
class AddSongCommand:
    event_id: uuid.UUID
    owner_id: uuid.UUID
    url: str
    now: datetime
    duration_seconds: int | None = None
    title: str | None = None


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
        self._participations = participations
        self._bans = bans
        self._songs = songs
        self._metadata = metadata

    def execute(self, command: AddSongCommand) -> Song:
        """The length lookup is a network call, so it runs with no lock held.

        The checks run again under the lock before the save, so two requests at once cannot
        both add the same song.
        """
        provider, external_id = self._check(command)
        details = song_details(
            self._metadata,
            provider,
            external_id,
            duration_seconds=command.duration_seconds,
            title=command.title,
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
        event = require_singer(
            self._events,
            self._participations,
            self._bans,
            event_id=command.event_id,
            participant_id=command.owner_id,
            now=command.now,
        )
        provider, external_id = parse_song_url(command.url)
        existing = self._songs.find_by_external(command.event_id, provider, external_id)
        if existing is not None:
            raise SongAlreadyAdded(existing.id)
        own = self._songs.list_for_owner(command.event_id, command.owner_id)
        check_share_open(
            used=used_seconds(own, command.owner_id),
            share=share_of(event, self._participations, command.now),
        )
        return provider, external_id
