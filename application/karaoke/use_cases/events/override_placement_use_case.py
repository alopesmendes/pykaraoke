"""Admin moves a participant to another placement."""

from dataclasses import replace

from application.karaoke.commands.events.override_placement_command import OverridePlacementCommand
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.events.event_checks import require_event
from application.karaoke.use_cases.playlist.song_withdrawal import withdraw_if_not_singing
from domain.karaoke.entities.participation_entity import Participation
from domain.karaoke.exceptions.participation_exceptions import ParticipationNotFound


class OverridePlacementUseCase:
    def __init__(
        self,
        events: EventRepository,
        participations: ParticipationRepository,
        songs: SongRepository,
        duets: DuetRequestRepository,
    ):
        self._events = events
        self._participations = participations
        self._songs = songs
        self._duets = duets

    def execute(self, command: OverridePlacementCommand) -> Participation:
        require_event(self._events, command.event_id)
        current = self._participations.get(command.event_id, command.participant_id)
        if current is None:
            raise ParticipationNotFound(str(command.event_id))
        updated = replace(current, placement=command.placement)
        self._participations.update(updated)
        withdraw_if_not_singing(
            self._events,
            self._participations,
            self._songs,
            self._duets,
            event_id=command.event_id,
            participant_id=command.participant_id,
            now=command.now,
        )
        return updated
