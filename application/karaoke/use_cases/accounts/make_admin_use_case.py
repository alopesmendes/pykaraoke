"""Give a participant the admin role, by pseudo."""

from application.karaoke.commands.accounts.make_admin_command import MakeAdminCommand
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound


class MakeAdminUseCase:
    def __init__(self, participants: ParticipantRepository):
        self._participants = participants

    def execute(self, command: MakeAdminCommand) -> None:
        if not self._participants.grant_staff(command.pseudo):
            raise ParticipantNotFound(command.pseudo)
