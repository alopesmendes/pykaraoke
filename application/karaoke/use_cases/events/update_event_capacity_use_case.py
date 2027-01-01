"""Admin changes how many seats an event has.

A started event cannot change: its placements are history. Lowering keeps every placement, and is
refused if it would drop below the seats taken. Raising gives the new seats to the waiting list
once the sign-up deadline has passed; before it, the deadline run places everyone with the new
capacity.
"""

from dataclasses import replace

from application.karaoke.commands.events.place_waiting_command import PlaceWaitingCommand
from application.karaoke.commands.events.update_event_capacity_command import (
    UpdateEventCapacityCommand,
)
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.queries.events.get_event_query import GetEventQuery
from application.karaoke.use_cases.events.get_event_use_case import GetEventUseCase
from application.karaoke.use_cases.events.place_waiting_use_case import PlaceWaitingUseCase
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.exceptions.event_exceptions import EventStarted
from domain.karaoke.rules.event_rules import (
    check_capacity_covers_seats,
    check_new_event_capacity,
    is_closed,
    seats_taken,
)


class UpdateEventCapacityUseCase:
    def __init__(self, events: EventRepository, participations: ParticipationRepository):
        self._events = events
        self._participations = participations
        self._get_event = GetEventUseCase(events)
        self._place_waiting = PlaceWaitingUseCase(events, participations)

    def execute(self, command: UpdateEventCapacityCommand) -> Event:
        self._events.lock(command.event_id)
        event = self._get_event.execute(GetEventQuery(event_id=command.event_id))
        if is_closed(event, command.now):
            raise EventStarted(str(command.event_id))
        check_new_event_capacity(command.capacity)
        # replace() runs Event.__post_init__, which refuses a capacity below 1.
        updated = replace(event, capacity=command.capacity)
        taken = seats_taken(self._participations.list_for_event(command.event_id))
        check_capacity_covers_seats(command.capacity, taken)

        self._events.update_capacity(command.event_id, command.capacity)
        if command.now >= updated.signup_deadline:
            self._place_waiting.execute(PlaceWaitingCommand(event=updated))
        return updated
