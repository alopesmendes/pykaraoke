import uuid
from datetime import UTC, datetime, timedelta

import pytest

from domain.karaoke.entities.event_entity import Event
from domain.karaoke.exceptions.event_exceptions import InvalidEvent

START = datetime(2027, 1, 15, 18, tzinfo=UTC)


def make_event(**overrides) -> Event:
    fields = {
        "id": uuid.uuid4(),
        "title": "Karaoke",
        "place": "Bar",
        "starts_at": START,
        "capacity": 5,
        "signup_deadline": START - timedelta(days=1),
    }
    return Event(**{**fields, **overrides})


@pytest.mark.parametrize("field", ["capacity", "duration_minutes"])
def test_event_is_rejected_when_a_size_is_below_one(field):
    with pytest.raises(InvalidEvent):
        make_event(**{field: 0})


def test_event_is_rejected_when_the_deadline_is_after_the_start():
    with pytest.raises(InvalidEvent):
        make_event(signup_deadline=START + timedelta(seconds=1))
