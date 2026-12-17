import uuid
from dataclasses import replace
from datetime import timedelta

import pytest

from application.karaoke.queries.playlist.list_duet_inbox_query import ListDuetInboxQuery
from application.karaoke.use_cases.playlist.list_duet_inbox_use_case import ListDuetInboxUseCase
from domain.karaoke.entities.duet_request_entity import DuetStatus
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.exceptions.song_exceptions import NotSongOwner
from tests.fakes.builders.duet_builders import ask, song_of
from tests.fakes.builders.playlist_builders import BEFORE_DEADLINE, START, singer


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


def test_inbox_lists_only_the_pending_requests_on_my_songs(
    event, events, participations, bans, songs, duets, participants
):
    marie = singer(participations, event, participants, "marie")
    ana = singer(participations, event, participants, "ana")
    bruno = singer(participations, event, participants, "bruno")
    mine = song_of(songs, event, marie, title="Ne me quitte pas")
    other = song_of(songs, event, ana)
    pending = ask(events, participations, bans, songs, duets, event, mine, ana)
    answered = ask(events, participations, bans, songs, duets, event, mine, bruno)
    duets.update(replace(answered, status=DuetStatus.ACCEPTED))
    ask(events, participations, bans, songs, duets, event, other, marie)

    items = ListDuetInboxUseCase(events, songs, duets, participants).execute(
        ListDuetInboxQuery(event_id=event.id, owner_id=marie, now=BEFORE_DEADLINE)
    )

    assert [(i.request.id, i.song_title, i.requester_pseudo) for i in items] == [
        (pending.id, "Ne me quitte pas", "ana")
    ]


def test_inbox_is_refused_to_a_caller_with_no_songs_here(
    event, events, participations, songs, duets, participants
):
    marie = singer(participations, event, participants, "marie")
    ana = singer(participations, event, participants, "ana")
    song_of(songs, event, marie)

    with pytest.raises(NotSongOwner):
        ListDuetInboxUseCase(events, songs, duets, participants).execute(
            ListDuetInboxQuery(event_id=event.id, owner_id=ana, now=BEFORE_DEADLINE)
        )
