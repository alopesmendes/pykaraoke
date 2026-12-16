"""Removing songs when a person or an event goes away."""

import uuid
from datetime import datetime

from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.rules.event_rules import is_closed


def withdraw_songs(
    events: EventRepository,
    songs: SongRepository,
    duets: DuetRequestRepository,
    *,
    participant_id: uuid.UUID,
    now: datetime,
    event_id: uuid.UUID | None = None,
) -> None:
    """Remove a person's songs, and the duet requests they made, in open events.

    Closed events keep their history. A ban calls this directly. Stopping going or being
    refused goes through `withdraw_if_not_singing`.
    """
    open_events = [
        e
        for e in events.list_all()
        if not is_closed(e, now) and (event_id is None or e.id == event_id)
    ]
    open_song_ids = {s.id for e in open_events for s in songs.list_for_event(e.id)}
    own = [s for s in songs.list_for_participant(participant_id) if s.id in open_song_ids]
    duets.delete_for_songs([s.id for s in own])
    duets.delete_by_requester(participant_id, open_song_ids)
    for song in own:
        songs.delete(song.id)


def withdraw_if_not_singing(
    events: EventRepository,
    participations: ParticipationRepository,
    songs: SongRepository,
    duets: DuetRequestRepository,
    *,
    event_id: uuid.UUID,
    participant_id: uuid.UUID,
    now: datetime,
) -> None:
    """After any change of place: a person not going, or refused, loses their songs."""
    row = participations.get(event_id, participant_id)
    if row is None:
        return
    if row.intent is Intent.NOT_GOING or row.placement is Placement.REFUSED:
        withdraw_songs(
            events, songs, duets, participant_id=participant_id, now=now, event_id=event_id
        )


def remove_playlist(
    songs: SongRepository, duets: DuetRequestRepository, *, event_id: uuid.UUID
) -> None:
    """Remove every song and duet request of an event. Used when the event is deleted."""
    everything = songs.list_for_event(event_id)
    duets.delete_for_songs([s.id for s in everything])
    songs.delete_for_event(event_id)
