"""Shared setup for tests."""

import uuid
from datetime import timedelta

from application.karaoke.commands.events.sign_up_to_event_command import SignUpToEventCommand
from application.karaoke.use_cases.events.sign_up_to_event_use_case import SignUpToEventUseCase
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Participation
from tests.fakes.builders.playlist_builders import START


def add_big_event(events, *, capacity=5, starts_at=START, deadline=None) -> Event:
    event = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=starts_at,
        capacity=capacity,
        signup_deadline=deadline or starts_at - timedelta(days=1),
    )
    events.add(event)
    return event


def join_event(events, participations, bans, event, *, invites=0, now, who=None):
    who = who or uuid.uuid4()
    p = SignUpToEventUseCase(events, participations, bans).execute(
        SignUpToEventCommand(event_id=event.id, participant_id=who, invites=invites, now=now)
    )
    return who, p


def seed_previous(participations, events, *, placement, starts_at=START - timedelta(days=7)):
    """Put a participant's participation in an earlier event, with the given placement."""
    previous = add_big_event(events, starts_at=starts_at)
    who = uuid.uuid4()
    participations.add(
        Participation(
            id=uuid.uuid4(),
            event_id=previous.id,
            participant_id=who,
            intent=Intent.GOING,
            placement=placement,
            invites=0,
            signed_up_at=starts_at - timedelta(days=1),
        )
    )
    return who
