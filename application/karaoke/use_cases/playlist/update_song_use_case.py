"""A singer changes one of their songs."""

from dataclasses import replace

from application.karaoke.commands.playlist.update_song_command import UpdateSongCommand
from application.karaoke.ports.gateways.song_metadata_gateway import SongMetadataGateway
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.queries.playlist.get_own_song_query import GetOwnSongQuery
from application.karaoke.queries.playlist.get_time_share_query import GetTimeShareQuery
from application.karaoke.queries.playlist.require_singer_query import RequireSingerQuery
from application.karaoke.queries.playlist.resolve_song_details_query import ResolveSongDetailsQuery
from application.karaoke.use_cases.playlist.get_own_song_use_case import GetOwnSongUseCase
from application.karaoke.use_cases.playlist.get_time_share_use_case import GetTimeShareUseCase
from application.karaoke.use_cases.playlist.require_singer_use_case import RequireSingerUseCase
from application.karaoke.use_cases.playlist.resolve_song_details_use_case import (
    ResolveSongDetailsUseCase,
)
from domain.karaoke.entities.song_entity import Song, SongProvider
from domain.karaoke.exceptions.song_exceptions import SongAlreadyAdded
from domain.karaoke.rules.playlist_rules import (
    check_manual_duration,
    check_share_open,
    parse_song_url,
    used_seconds,
)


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
        self._songs = songs
        self._require_singer = RequireSingerUseCase(events, participations, bans)
        self._get_time_share = GetTimeShareUseCase(participations)
        self._resolve_song_details = ResolveSongDetailsUseCase(metadata)
        self._get_own_song = GetOwnSongUseCase(songs)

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
            found = self._resolve_song_details.execute(
                ResolveSongDetailsQuery(provider=provider, external_id=external_id)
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
        event = self._require_singer.execute(
            RequireSingerQuery(
                event_id=command.event_id, participant_id=command.owner_id, now=command.now
            )
        )
        song = self._get_own_song.execute(
            GetOwnSongQuery(
                event_id=command.event_id, song_id=command.song_id, owner_id=command.owner_id
            )
        )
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
            share=self._get_time_share.execute(GetTimeShareQuery(event=event, now=command.now)),
        )
        return song, provider, external_id, url
