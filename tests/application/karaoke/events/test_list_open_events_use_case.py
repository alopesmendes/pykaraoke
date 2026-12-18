from datetime import timedelta

from application.karaoke.queries.events.list_open_events_query import ListOpenEventsQuery
from application.karaoke.use_cases.events.list_open_events_use_case import ListOpenEventsUseCase
from tests.fakes.builders.event_builders import add_big_event
from tests.fakes.builders.playlist_builders import BEFORE_DEADLINE, START


def test_open_events_hide_events_that_are_over(events):
    upcoming = add_big_event(events, starts_at=START)
    add_big_event(events, starts_at=START - timedelta(days=30))

    assert [
        e.id
        for e in ListOpenEventsUseCase(events).execute(ListOpenEventsQuery(now=BEFORE_DEADLINE))
    ] == [upcoming.id]
