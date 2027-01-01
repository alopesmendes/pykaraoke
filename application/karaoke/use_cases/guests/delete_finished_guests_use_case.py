"""Delete the guests whose latest event is over. A guest stays while any of their events is open.

A guest with no event left is deleted too. Deleting a guest deletes their participations.
"""

from application.karaoke.commands.guests.delete_finished_guests_command import (
    DeleteFinishedGuestsCommand,
)
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from domain.karaoke.rules.event_rules import has_ended


class DeleteFinishedGuestsUseCase:
    def __init__(
        self,
        events: EventRepository,
        participants: ParticipantRepository,
        participations: ParticipationRepository,
    ):
        self._events = events
        self._participants = participants
        self._participations = participations

    def execute(self, command: DeleteFinishedGuestsCommand) -> int:
        """Return how many guests were deleted."""
        removed = 0
        for guest in self._participants.list_guests():
            linked = self._participations.list_for_participant(guest.id)
            events = self._events.get_many(p.event_id for p in linked)
            if any(not has_ended(event, command.now) for event in events.values()):
                continue
            self._participants.delete(guest.id)
            removed += 1
        return removed
