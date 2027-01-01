import uuid
from datetime import timedelta

from application.karaoke.queries.events.list_open_events_query import ListOpenEventsQuery
from application.karaoke.use_cases.events.list_open_events_use_case import ListOpenEventsUseCase
from domain.karaoke.entities.participant_entity import ParticipantRole
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import BEFORE_DEADLINE, START


def test_open_events_hide_events_that_are_over(events, participations):
    upcoming = add_big_event(events, starts_at=START)
    add_big_event(events, starts_at=START - timedelta(days=30))

    assert [
        e.id
        for e in ListOpenEventsUseCase(events, participations).execute(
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

    assert [e.id for e in seen] == [linked.id]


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

    assert {e.id for e in seen} == {first.id, second.id}
