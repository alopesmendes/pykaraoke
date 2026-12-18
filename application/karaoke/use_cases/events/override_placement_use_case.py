"""Admin moves a participant to another placement."""

from dataclasses import replace

from application.karaoke.commands.events.override_placement_command import OverridePlacementCommand
from application.karaoke.commands.playlist.withdraw_songs_if_not_singing_command import (
    WithdrawSongsIfNotSingingCommand,
)
from application.karaoke.ports.repositories.duet_request_repository import DuetRequestRepository
from application.karaoke.ports.repositories.event_repository import EventRepository
from application.karaoke.ports.repositories.participation_repository import ParticipationRepository
from application.karaoke.ports.repositories.song_repository import SongRepository
from application.karaoke.use_cases.events.event_checks import require_event
from application.karaoke.use_cases.playlist.withdraw_songs_if_not_singing_use_case import (
    WithdrawSongsIfNotSingingUseCase,
)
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
        self._withdraw_if_not_singing = WithdrawSongsIfNotSingingUseCase(
            events, participations, songs, duets
        )

    def execute(self, command: OverridePlacementCommand) -> Participation:
        require_event(self._events, command.event_id)
        current = self._participations.get(command.event_id, command.participant_id)
        if current is None:
            raise ParticipationNotFound(str(command.event_id))
        updated = replace(current, placement=command.placement)
        self._participations.update(updated)
        self._withdraw_if_not_singing.execute(
            WithdrawSongsIfNotSingingCommand(
                event_id=command.event_id, participant_id=command.participant_id, now=command.now
            )
        )
        return updated
