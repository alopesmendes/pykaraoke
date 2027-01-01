import uuid
from datetime import timedelta

from application.karaoke.queries.events.list_open_events_query import ListOpenEventsQuery
from application.karaoke.use_cases.events.list_open_events_use_case import ListOpenEventsUseCase
from domain.karaoke.entities.participant_entity import ParticipantRole
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import AFTER_DEADLINE, BEFORE_DEADLINE, START


def test_open_events_hide_events_that_are_over(events, participations):
    upcoming = add_big_event(events, starts_at=START)
    add_big_event(events, starts_at=START - timedelta(days=30))

    assert [
        row.event.id
        for row in ListOpenEventsUseCase(events, participations).execute(
            ListOpenEventsQuery(now=BEFORE_DEADLINE)
        )
    ] == [upcoming.id]


def test_guest_sees_only_linked_events(events, participations, bans):
    linked = add_big_event(events, starts_at=START)
    add_big_event(events, starts_at=START + timedelta(days=7))
    guest = uuid.uuid4()
    join_event(events, participations, bans, linked, now=BEFORE_DEADLINE, who=guest)

    seen = ListOpenEventsUseCase(events, participations).execute(
        ListOpenEventsQuery(now=BEFORE_DEADLINE, viewer_id=guest, viewer_role=ParticipantRole.GUEST)
    )

    assert [row.event.id for row in seen] == [linked.id]


def test_participant_still_sees_every_open_event(events, participations, bans):
    first = add_big_event(events, starts_at=START)
    second = add_big_event(events, starts_at=START + timedelta(days=7))
    member = uuid.uuid4()
    join_event(events, participations, bans, first, now=BEFORE_DEADLINE, who=member)

    seen = ListOpenEventsUseCase(events, participations).execute(
        ListOpenEventsQuery(
            now=BEFORE_DEADLINE, viewer_id=member, viewer_role=ParticipantRole.PARTICIPANT
        )
    )

    assert {row.event.id for row in seen} == {first.id, second.id}


def test_each_open_event_carries_the_seats_its_participants_take(events, participations, bans):
    event = add_big_event(events, starts_at=START, capacity=12)
    join_event(events, participations, bans, event, invites=2, now=AFTER_DEADLINE)
    join_event(events, participations, bans, event, invites=0, now=AFTER_DEADLINE)

    [row] = ListOpenEventsUseCase(events, participations).execute(
        ListOpenEventsQuery(now=AFTER_DEADLINE)
    )

    assert (row.event.id, row.seats_taken) == (event.id, 4)
