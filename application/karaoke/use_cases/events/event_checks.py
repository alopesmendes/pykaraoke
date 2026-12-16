"""Rules shared by the event use cases."""

import uuid
from dataclasses import replace
from datetime import datetime

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.exceptions.event_exceptions import EventClosed, EventNotFound
from domain.karaoke.rules.event_rules import (
    has_room,
    is_closed,
    order_for_placement,
    priority_tier,
    seats_taken,
)


def require_event(events: EventRepository, event_id: uuid.UUID) -> Event:
    event = events.get(event_id)
    if event is None:
        raise EventNotFound(str(event_id))
    return event


def require_open_event(events: EventRepository, event_id: uuid.UUID, now: datetime) -> Event:
    event = require_event(events, event_id)
    if is_closed(event, now):
        raise EventClosed(str(event_id))
    return event


def place_waiting(
    events: EventRepository, event: Event, participations: ParticipationRepository
) -> None:
    """Accept waiting, going participants in priority order while seats are left.

    A participant too big for the seats left is skipped, and smaller ones after them can still
    take a place. Runs at the deadline, and again whenever a seat may have freed up.
    """
    events.lock(event.id)
    rows = participations.list_for_event(event.id)
    used = seats_taken(rows)
    waiting = [p for p in rows if p.placement is Placement.WAITING and p.intent is Intent.GOING]
    entries = [
        (p, priority_tier(participations.last_before(p.participant_id, event.starts_at)))
        for p in waiting
    ]
    for p in order_for_placement(entries):
        if has_room(event, others_seats=used, new_invites=p.invites):
            participations.update(replace(p, placement=Placement.ACCEPTED))
            used += 1 + p.invites
