"""Reads the frontend needs: the caller's profile and the duet requests waiting on their songs.

They run on the in-memory fakes in conftest.py, so they need no database.
"""

import uuid
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from application.karaoke.services import get_profile, list_duet_inbox, request_duet
from domain.karaoke.entities import (
    DuetStatus,
    Event,
    Intent,
    Participant,
    Participation,
    Placement,
    Song,
    SongProvider,
)
from domain.karaoke.exceptions import NotSongOwner, ParticipantNotFound

START = datetime(2027, 1, 10, 20, 0, tzinfo=UTC)
BEFORE_DEADLINE = START - timedelta(days=5)


@pytest.fixture
def event(events):
    new = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=START,
        capacity=3,
        signup_deadline=START - timedelta(days=1),
        duration_minutes=180,
    )
    events.add(new)
    return new


def singer(participants, participations, event, pseudo) -> uuid.UUID:
    person = Participant(id=uuid.uuid4(), fullname=pseudo.title(), pseudo=pseudo, created_at=START)
    participants.add_with_password(person, "hash")
    participations.add(
        Participation(
            id=uuid.uuid4(),
            event_id=event.id,
            participant_id=person.id,
            intent=Intent.GOING,
            placement=Placement.ACCEPTED,
            invites=0,
            signed_up_at=START - timedelta(days=5),
        )
    )
    return person.id


def song_of(songs, event, owner, title="Track"):
    song = Song(
        id=uuid.uuid4(),
        event_id=event.id,
        owner_id=owner,
        provider=SongProvider.YOUTUBE,
        external_id=uuid.uuid4().hex[:11],
        url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        title=title,
        duration_seconds=200,
        added_at=START,
    )
    songs.add(song)
    return song


def ask(events, participations, bans, songs, duets, event, song, who):
    return request_duet(
        events,
        participations,
        bans,
        songs,
        duets,
        event_id=event.id,
        song_id=song.id,
        requester_id=who,
        now=BEFORE_DEADLINE,
    )


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------


def test_profile_gives_the_name_and_the_staff_flag_the_caller_passed(participants):
    marie = Participant(id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=START)
    participants.add_with_password(marie, "hash")

    profile = get_profile(participants, participant_id=marie.id, is_staff=True)

    assert (profile.pseudo, profile.fullname, profile.is_staff) == ("marie", "Marie Curie", True)


def test_profile_of_a_vanished_participant_is_refused(participants):
    with pytest.raises(ParticipantNotFound):
        get_profile(participants, participant_id=uuid.uuid4(), is_staff=False)


# ---------------------------------------------------------------------------
# Duet inbox
# ---------------------------------------------------------------------------


def test_inbox_lists_only_the_pending_requests_on_my_songs(
    event, events, participations, bans, songs, duets, participants
):
    marie = singer(participants, participations, event, "marie")
    ana = singer(participants, participations, event, "ana")
    bruno = singer(participants, participations, event, "bruno")
    mine = song_of(songs, event, marie, title="Ne me quitte pas")
    other = song_of(songs, event, ana)
    pending = ask(events, participations, bans, songs, duets, event, mine, ana)
    answered = ask(events, participations, bans, songs, duets, event, mine, bruno)
    duets.update(replace(answered, status=DuetStatus.ACCEPTED))
    ask(events, participations, bans, songs, duets, event, other, marie)

    items = list_duet_inbox(
        events,
        songs,
        duets,
        participants,
        event_id=event.id,
        owner_id=marie,
        now=BEFORE_DEADLINE,
    )

    assert [(i.request.id, i.song_title, i.requester_pseudo) for i in items] == [
        (pending.id, "Ne me quitte pas", "ana")
    ]


def test_inbox_is_refused_to_a_caller_with_no_songs_here(
    event, events, participations, bans, songs, duets, participants
):
    marie = singer(participants, participations, event, "marie")
    ana = singer(participants, participations, event, "ana")
    song_of(songs, event, marie)

    with pytest.raises(NotSongOwner):
        list_duet_inbox(
            events,
            songs,
            duets,
            participants,
            event_id=event.id,
            owner_id=ana,
            now=BEFORE_DEADLINE,
        )
