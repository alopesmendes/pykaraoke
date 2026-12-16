"""Admin lifts a ban."""

import uuid
from dataclasses import dataclass

from application.karaoke.ports.repositories.ban_repository import BanRepository
from domain.karaoke.exceptions.ban_exceptions import BanNotFound


@dataclass(frozen=True)
class UnbanParticipantCommand:
    participant_id: uuid.UUID
    event_id: uuid.UUID | None


class UnbanParticipantUseCase:
    def __init__(self, bans: BanRepository):
        self._bans = bans

    def execute(self, command: UnbanParticipantCommand) -> None:
        """Past placements are not restored."""
        if not self._bans.remove(command.participant_id, command.event_id):
            raise BanNotFound(str(command.participant_id))
