from datetime import UTC, datetime, timedelta

import pytest

from application.karaoke.commands.events.create_event_command import CreateEventCommand
from application.karaoke.use_cases.events.create_event_use_case import CreateEventUseCase
from domain.karaoke.entities.event_entity import (
    DEFAULT_CAPACITY,
    DEFAULT_DURATION_MINUTES,
    DEFAULT_PLACE,
    DEFAULT_TITLE,
)
from domain.karaoke.exceptions.event_exceptions import InvalidEvent
from tests.fakes.builders.playlist_builders import START

NOW = datetime(2027, 1, 6, 12, 0, tzinfo=UTC)  # a Wednesday


def test_admin_sets_the_event_length(events):
    created = CreateEventUseCase(events).execute(
        CreateEventCommand(
            now=NOW,
            title="Karaoke",
            place="Chez Marie",
            starts_at=START,
            capacity=3,
            duration_minutes=150,
        )
    )
    assert created.duration_minutes == 150


def test_event_length_below_one_minute_is_refused(events):
    with pytest.raises(InvalidEvent):
        CreateEventUseCase(events).execute(
            CreateEventCommand(
                now=NOW, title="K", place="P", starts_at=START, capacity=3, duration_minutes=0
            )
        )


def test_event_length_over_six_hours_is_refused(events):
    with pytest.raises(InvalidEvent):
        CreateEventUseCase(events).execute(
            CreateEventCommand(
                now=NOW, title="K", place="P", starts_at=START, capacity=3, duration_minutes=361
            )
        )

    assert events.list_all() == []


def test_create_event_defaults_the_deadline_to_the_day_before(events):
    event = CreateEventUseCase(events).execute(
        CreateEventCommand(
            now=NOW, title="Karaoke", place="Chez Marie", starts_at=START, capacity=5
        )
    )

    assert event.signup_deadline == START - timedelta(days=1)
    assert events.get(event.id) == event


def test_create_event_keeps_an_explicit_deadline(events):
    event = CreateEventUseCase(events).execute(
        CreateEventCommand(
            now=NOW,
            title="Karaoke",
            place="Chez Marie",
            starts_at=START,
            capacity=5,
            signup_deadline=START - timedelta(hours=6),
        )
    )

    assert event.signup_deadline == START - timedelta(hours=6)


def test_create_event_refuses_a_deadline_after_the_start(events):
    with pytest.raises(InvalidEvent):
        CreateEventUseCase(events).execute(
            CreateEventCommand(
                now=NOW,
                title="Karaoke",
                place="Chez Marie",
                starts_at=START,
                capacity=5,
                signup_deadline=START + timedelta(hours=1),
            )
        )
    assert events.list_all() == []


def test_create_event_refuses_a_capacity_below_one(events):
    with pytest.raises(InvalidEvent):
        CreateEventUseCase(events).execute(
            CreateEventCommand(
                now=NOW, title="Karaoke", place="Chez Marie", starts_at=START, capacity=0
            )
        )


def test_create_event_with_nothing_but_the_clock_applies_every_default(events):
    event = CreateEventUseCase(events).execute(CreateEventCommand(now=NOW))

    assert event.title == DEFAULT_TITLE
    assert event.place == DEFAULT_PLACE
    assert event.capacity == DEFAULT_CAPACITY == 12
    assert event.duration_minutes == DEFAULT_DURATION_MINUTES == 180
    assert event.starts_at == datetime(2027, 1, 9, 18, 0, tzinfo=event.starts_at.tzinfo)
    assert event.starts_at.utcoffset() == timedelta(hours=1)  # Paris in winter
    assert events.get(event.id) == event


def test_default_deadline_is_still_the_day_before_the_default_start(events):
    event = CreateEventUseCase(events).execute(CreateEventCommand(now=NOW))

    assert event.signup_deadline == event.starts_at - timedelta(days=1)


def test_sent_values_replace_the_defaults(events):
    event = CreateEventUseCase(events).execute(
        CreateEventCommand(
            now=NOW,
            title="Soirée",
            place="Chez Marie",
            starts_at=START,
            capacity=3,
            duration_minutes=60,
        )
    )

    assert (event.title, event.place, event.starts_at) == ("Soirée", "Chez Marie", START)
    assert (event.capacity, event.duration_minutes) == (3, 60)


def test_an_explicit_zero_is_not_replaced_by_a_default(events):
    with pytest.raises(InvalidEvent):
        CreateEventUseCase(events).execute(CreateEventCommand(now=NOW, capacity=0))


def test_create_event_refuses_more_than_twenty_seats_and_stores_nothing(events):
    with pytest.raises(InvalidEvent):
        CreateEventUseCase(events).execute(CreateEventCommand(now=NOW, capacity=21))

    assert events.list_all() == []
