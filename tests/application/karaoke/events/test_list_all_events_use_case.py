from datetime import timedelta

from application.karaoke.queries.events.list_all_events_query import ListAllEventsQuery
from application.karaoke.use_cases.events.list_all_events_use_case import ListAllEventsUseCase
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import AFTER_DEADLINE, BEFORE_DEADLINE, START


def test_admin_list_keeps_closed_events_and_flags_them(events, participations):
    upcoming = add_big_event(events, starts_at=START)
    past = add_big_event(events, starts_at=START - timedelta(days=30))

    rows = ListAllEventsUseCase(events, participations).execute(
        ListAllEventsQuery(now=BEFORE_DEADLINE)
    )

    assert [(r.event.id, r.is_closed) for r in rows] == [(past.id, True), (upcoming.id, False)]


def test_admin_list_counts_the_seats_each_event_has_taken(events, participations, bans):
    event = add_big_event(events, capacity=5, starts_at=START)
    other = add_big_event(events, capacity=5, starts_at=START)
    join_event(events, participations, bans, event, now=AFTER_DEADLINE, invites=2)
    join_event(events, participations, bans, other, now=BEFORE_DEADLINE)

    rows = {
        r.event.id: r.seats_taken
        for r in ListAllEventsUseCase(events, participations).execute(
            ListAllEventsQuery(now=BEFORE_DEADLINE)
        )
    }

    assert rows == {event.id: 3, other.id: 0}
