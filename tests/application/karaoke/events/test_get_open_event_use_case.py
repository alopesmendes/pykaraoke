import pytest

from application.karaoke.queries.events.get_open_event_query import GetOpenEventQuery
from application.karaoke.use_cases.events.get_open_event_use_case import GetOpenEventUseCase
from domain.karaoke.exceptions.event_exceptions import EventClosed
from tests.fakes.builders.event_builders import add_big_event
from tests.fakes.builders.playlist_builders import AFTER_START


def test_a_closed_event_cannot_be_opened_by_a_participant(events):
    event = add_big_event(events)

    with pytest.raises(EventClosed):
        GetOpenEventUseCase(events).execute(GetOpenEventQuery(event_id=event.id, now=AFTER_START))
