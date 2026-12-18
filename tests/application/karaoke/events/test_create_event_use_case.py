from datetime import timedelta

import pytest

from application.karaoke.commands.events.create_event_command import CreateEventCommand
from application.karaoke.use_cases.events.create_event_use_case import CreateEventUseCase
from domain.karaoke.exceptions.event_exceptions import InvalidEvent
from tests.fakes.builders.playlist_builders import START


def test_admin_sets_the_event_length(events):
    created = CreateEventUseCase(events).execute(
        CreateEventCommand(
            title="Karaoke", place="Chez Marie", starts_at=START, capacity=3, duration_minutes=150
        )
    )
    assert created.duration_minutes == 150


def test_event_length_below_one_minute_is_refused(events):
    with pytest.raises(InvalidEvent):
        CreateEventUseCase(events).execute(
            CreateEventCommand(
                title="K", place="P", starts_at=START, capacity=3, duration_minutes=0
            )
        )


def test_event_length_over_six_hours_is_refused(events):
    with pytest.raises(InvalidEvent):
        CreateEventUseCase(events).execute(
            CreateEventCommand(
                title="K", place="P", starts_at=START, capacity=3, duration_minutes=361
            )
        )

    assert events.list_all() == []


def test_create_event_defaults_the_deadline_to_the_day_before(events):
    event = CreateEventUseCase(events).execute(
        CreateEventCommand(title="Karaoke", place="Chez Marie", starts_at=START, capacity=5)
    )

    assert event.signup_deadline == START - timedelta(days=1)
    assert events.get(event.id) == event


def test_create_event_keeps_an_explicit_deadline(events):
    event = CreateEventUseCase(events).execute(
        CreateEventCommand(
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
            CreateEventCommand(title="Karaoke", place="Chez Marie", starts_at=START, capacity=0)
        )
