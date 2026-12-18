"""Placement at the sign-up deadline."""

from application.karaoke.commands.events.place_due_events_command import PlaceDueEventsCommand
from application.karaoke.commands.events.place_waiting_command import PlaceWaitingCommand
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.use_cases.events.place_waiting_use_case import PlaceWaitingUseCase
from domain.karaoke.rules.event_rules import is_closed


class PlaceDueEventsUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._events = events
        self._place_waiting = PlaceWaitingUseCase(events, participations)

    def execute(self, command: PlaceDueEventsCommand) -> None:
        """Run placement for every open event whose sign-up deadline has passed."""
        for event in self._events.list_all():
            if command.now >= event.signup_deadline and not is_closed(event, command.now):
                self._place_waiting.execute(PlaceWaitingCommand(event=event))
