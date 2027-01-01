"""Give free seats to the waiting list."""

from dataclasses import replace

from application.karaoke.commands.events.place_waiting_command import PlaceWaitingCommand
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.get_event_query import GetEventQuery
from application.karaoke.use_cases.events.get_event_use_case import GetEventUseCase
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.rules.event_rules import (
    has_room,
    order_for_placement,
    priority_tier,
    seats_taken,
)


class PlaceWaitingUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._events = events
        self._participations = participations
        self._get_event = GetEventUseCase(events)

    def execute(self, command: PlaceWaitingCommand) -> None:
        """Accept waiting, going participants in priority order while seats are left.

        A participant too big for the seats left is skipped, and smaller ones after them can
        still take a place. Runs at the deadline, and again whenever a seat may have freed up.
        """
        self._events.lock(command.event.id)
        # The event the caller passed may be stale: a capacity change can land before the lock.
        event = self._get_event.execute(GetEventQuery(event_id=command.event.id))
        rows = self._participations.list_for_event(command.event.id)
        used = seats_taken(rows)
        waiting = [p for p in rows if p.placement is Placement.WAITING and p.intent is Intent.GOING]
        entries = [
            (
                p,
                priority_tier(
                    self._participations.last_before(p.participant_id, command.event.starts_at)
                ),
            )
            for p in waiting
        ]
        for p in order_for_placement(entries):
            if has_room(event, others_seats=used, new_invites=p.invites):
                self._participations.update(replace(p, placement=Placement.ACCEPTED))
                used += 1 + p.invites
