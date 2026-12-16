"""Placement at the sign-up deadline."""

from dataclasses import dataclass
from datetime import datetime

from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.use_cases.events.event_checks import place_waiting
from domain.karaoke.rules.event_rules import is_closed


@dataclass(frozen=True)
class PlaceDueEventsCommand:
    now: datetime


class PlaceDueEventsUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._events = events
        self._participations = participations

    def execute(self, command: PlaceDueEventsCommand) -> None:
        """Run placement for every open event whose sign-up deadline has passed."""
        for event in self._events.list_all():
            if command.now >= event.signup_deadline and not is_closed(event, command.now):
                place_waiting(self._events, event, self._participations)
