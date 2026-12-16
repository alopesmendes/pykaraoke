"""A singer changes one of their songs."""

import uuid
from dataclasses import dataclass, replace
from datetime import datetime

from application.karaoke.ports.gateways.song_metadata_gateway import SongMetadataGateway
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.playlist.playlist_checks import (
    own_song,
    require_singer,
    share_of,
    song_details,
)
from domain.karaoke.entities.song_entity import Song, SongProvider
from domain.karaoke.exceptions.song_exceptions import SongAlreadyAdded
from domain.karaoke.rules.playlist_rules import (
    check_manual_duration,
    check_share_open,
    parse_song_url,
    used_seconds,
)


@dataclass(frozen=True)
class UpdateSongCommand:
    event_id: uuid.UUID
    song_id: uuid.UUID
    owner_id: uuid.UUID
    now: datetime
    url: str | None = None
    duration_seconds: int | None = None
    title: str | None = None


class UpdateSongUseCase:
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

    def execute(self, command: UpdateSongCommand) -> Song:
        """A length given here corrects the stored one.

        The lookup runs with no lock held. The checks run again under the lock before the save.
        """
        song, provider, external_id, _new_url = self._check(command)
        duration, title = song.duration_seconds, song.title
        if command.duration_seconds is not None:
            check_manual_duration(command.duration_seconds)
            duration = command.duration_seconds
        elif command.url is not None:
            found = song_details(
                self._metadata, provider, external_id, duration_seconds=None, title=None
            )
            duration, title = found.duration_seconds, found.title
        if command.title is not None:
            title = command.title.strip() or title

        self._events.lock(command.event_id)
        song, provider, external_id, url = self._check(command)
        updated = replace(
            song,
            provider=provider,
            external_id=external_id,
            url=url,
            title=title,
            duration_seconds=duration,
        )
        self._songs.update(updated)
        return updated

    def _check(self, command: UpdateSongCommand) -> tuple[Song, SongProvider, str, str]:
        """Every refusal for an edit, with no lookup. Returns the song and its new link."""
        event = require_singer(
            self._events,
            self._participations,
            self._bans,
            event_id=command.event_id,
            participant_id=command.owner_id,
            now=command.now,
        )
        song = own_song(self._songs, command.event_id, command.song_id, command.owner_id)
        provider, external_id, url = song.provider, song.external_id, song.url
        if command.url is not None:
            provider, external_id = parse_song_url(command.url)
            clash = self._songs.find_by_external(command.event_id, provider, external_id)
            if clash is not None and clash.id != song.id:
                raise SongAlreadyAdded(clash.id)
            url = command.url.strip()
        others = [
            s
            for s in self._songs.list_for_owner(command.event_id, command.owner_id)
            if s.id != song.id
        ]
        check_share_open(
            used=used_seconds(others, command.owner_id),
            share=share_of(event, self._participations, command.now),
        )
        return song, provider, external_id, url
