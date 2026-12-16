"""Rules shared by the playlist and duet use cases."""

import uuid
from datetime import datetime

from application.karaoke.ports.gateways.song_metadata_gateway import (
    SongMetadata,
    SongMetadataGateway,
)
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.events.event_checks import require_open_event
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.entities.song_entity import Song, SongProvider
from domain.karaoke.exceptions.ban_exceptions import BannedFromEvent
from domain.karaoke.exceptions.participation_exceptions import ParticipationNotFound
from domain.karaoke.exceptions.song_exceptions import (
    DurationRequired,
    NotASinger,
    NotSongOwner,
    SongLookupFailed,
    SongNotFound,
)
from domain.karaoke.rules.playlist_rules import (
    check_manual_duration,
    singer_count,
    time_share_seconds,
)


def singers_of(event: Event, participations: ParticipationRepository, now: datetime) -> int:
    rows = participations.list_for_event(event.id)
    accepted_going = sum(
        1 for p in rows if p.placement is Placement.ACCEPTED and p.intent is Intent.GOING
    )
    return singer_count(event, accepted_going=accepted_going, now=now)


def share_of(event: Event, participations: ParticipationRepository, now: datetime) -> int:
    return time_share_seconds(event, singers_of(event, participations, now))


def require_reader(
    events: EventRepository,
    participations: ParticipationRepository,
    *,
    event_id: uuid.UUID,
    participant_id: uuid.UUID,
    now: datetime,
) -> Event:
    """Only going participants read the playlist and the budget. Anyone else gets 404."""
    event = require_open_event(events, event_id, now)
    row = participations.get(event_id, participant_id)
    if row is None or row.intent is not Intent.GOING:
        raise ParticipationNotFound(str(event_id))
    return event


def require_singer(
    events: EventRepository,
    participations: ParticipationRepository,
    bans: BanRepository,
    *,
    event_id: uuid.UUID,
    participant_id: uuid.UUID,
    now: datetime,
) -> Event:
    """Only accepted, going participants add songs or ask for duets."""
    event = require_open_event(events, event_id, now)
    if bans.is_banned_from(participant_id, event_id):
        raise BannedFromEvent(str(event_id))
    row = participations.get(event_id, participant_id)
    if row is None:
        raise ParticipationNotFound(str(event_id))
    if row.intent is not Intent.GOING or row.placement is not Placement.ACCEPTED:
        raise NotASinger(str(event_id))
    return event


def song_in_event(songs: SongRepository, event_id: uuid.UUID, song_id: uuid.UUID) -> Song:
    song = songs.get(song_id)
    if song is None or song.event_id != event_id:
        raise SongNotFound(str(song_id))
    return song


def own_song(
    songs: SongRepository, event_id: uuid.UUID, song_id: uuid.UUID, owner_id: uuid.UUID
) -> Song:
    song = song_in_event(songs, event_id, song_id)
    if song.owner_id != owner_id:
        raise NotSongOwner(str(song_id))
    return song


def song_details(
    metadata: SongMetadataGateway,
    provider: SongProvider,
    external_id: str,
    *,
    duration_seconds: int | None,
    title: str | None,
) -> SongMetadata:
    """The lookup first. A length typed by the singer is used only when the lookup fails."""
    try:
        return metadata.fetch(provider, external_id)
    except SongLookupFailed as exc:
        if duration_seconds is None:
            raise DurationRequired(external_id) from exc
    check_manual_duration(duration_seconds)
    return SongMetadata(
        title=(title or "").strip() or external_id, duration_seconds=duration_seconds
    )
