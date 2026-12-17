import pytest

from application.karaoke.queries.events.get_own_participation_query import GetOwnParticipationQuery
from application.karaoke.use_cases.events.get_own_participation_use_case import (
    GetOwnParticipationUseCase,
)
from domain.karaoke.exceptions.event_exceptions import EventClosed
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import AFTER_DEADLINE, AFTER_START, BEFORE_DEADLINE


def test_own_placement_is_visible_while_the_event_is_open(events, participations, bans):
    event = add_big_event(events)
    who, p = join_event(events, participations, bans, event, now=AFTER_DEADLINE)

    own = GetOwnParticipationUseCase(events, participations).execute(
        GetOwnParticipationQuery(event_id=event.id, participant_id=who, now=AFTER_DEADLINE)
    )

    assert own == p


def test_own_placement_on_a_closed_event_is_refused(events, participations, bans):
    event = add_big_event(events)
    who, _ = join_event(events, participations, bans, event, now=BEFORE_DEADLINE)

    with pytest.raises(EventClosed):
        GetOwnParticipationUseCase(events, participations).execute(
            GetOwnParticipationQuery(event_id=event.id, participant_id=who, now=AFTER_START)
        )
