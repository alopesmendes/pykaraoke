"""Admin lifts a ban."""

from application.karaoke.commands.events.unban_participant_command import UnbanParticipantCommand
from application.karaoke.ports.repositories.ban_repository import BanRepository
from domain.karaoke.exceptions.ban_exceptions import BanNotFound


class UnbanParticipantUseCase:
    def __init__(self, bans: BanRepository):
        self._bans = bans

    def execute(self, command: UnbanParticipantCommand) -> None:
        """Past placements are not restored."""
        if not self._bans.remove(command.participant_id, command.event_id):
            raise BanNotFound(str(command.participant_id))
