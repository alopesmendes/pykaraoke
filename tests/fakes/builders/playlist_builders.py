"""Shared setup for tests."""

import uuid
from datetime import UTC, datetime, timedelta

from application.karaoke.commands.playlist.add_song_command import AddSongCommand
from application.karaoke.ports.gateways.song_metadata_gateway import SongMetadata
from application.karaoke.use_cases.playlist.add_song_use_case import AddSongUseCase
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement

START = datetime(2027, 1, 10, 20, 0, tzinfo=UTC)


DEADLINE = START - timedelta(days=1)


BEFORE_DEADLINE = DEADLINE - timedelta(days=2)


AFTER_DEADLINE = DEADLINE + timedelta(hours=1)


AFTER_START = START + timedelta(hours=1)


YOUTUBE_ID = "dQw4w9WgXcQ"


YOUTUBE_URL = f"https://www.youtube.com/watch?v={YOUTUBE_ID}"


OTHER_YOUTUBE_ID = "9bZkp7q19f0"


OTHER_YOUTUBE_URL = f"https://www.youtube.com/watch?v={OTHER_YOUTUBE_ID}"


def add_event(events, *, capacity=3, duration_minutes=180, starts_at=START, deadline=None):
    new = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=starts_at,
        capacity=capacity,
        signup_deadline=deadline or starts_at - timedelta(days=1),
        duration_minutes=duration_minutes,
    )
    events.add(new)
    return new


def add_person(participants, pseudo: str) -> uuid.UUID:
    person = Participant(id=uuid.uuid4(), fullname=pseudo.title(), pseudo=pseudo, created_at=START)
    participants.add_with_password(person, "hash")
    return person.id


def seat(participations, event, who, *, intent=Intent.GOING, placement=Placement.ACCEPTED):
    """Give a participant a place directly, so a test starts from a known roster."""
    participations.add(
        Participation(
            id=uuid.uuid4(),
            event_id=event.id,
            participant_id=who,
            intent=intent,
            placement=placement,
            invites=0,
            signed_up_at=START - timedelta(days=5),
        )
    )
    return who


def singer(participations, event, participants, pseudo):
    return seat(participations, event, add_person(participants, pseudo))


def add(events, participations, bans, songs, metadata, event, who, url, *, now=None, **kwargs):
    return AddSongUseCase(events, participations, bans, songs, metadata).execute(
        AddSongCommand(
            event_id=event.id, owner_id=who, url=url, now=now or BEFORE_DEADLINE, **kwargs
        )
    )


def known_track(metadata, provider, external_id, seconds, title="Track"):
    metadata.tracks[(provider, external_id)] = SongMetadata(title=title, duration_seconds=seconds)
