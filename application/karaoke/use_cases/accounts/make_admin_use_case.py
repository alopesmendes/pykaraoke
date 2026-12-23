"""Give a participant the admin role, by pseudo. An admin is also a verified account."""

from application.karaoke.commands.accounts.make_admin_command import MakeAdminCommand
from application.karaoke.commands.accounts.validate_account_command import ValidateAccountCommand
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.use_cases.accounts.validate_account_use_case import ValidateAccountUseCase
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound


class MakeAdminUseCase:
    def __init__(self, participants: ParticipantRepository):
        self._participants = participants
        self._validate_account = ValidateAccountUseCase(participants)

    def execute(self, command: MakeAdminCommand) -> None:
        found = self._participants.find_by_pseudo(command.pseudo)
        if found is None:
            raise ParticipantNotFound(command.pseudo)
        person, _password_hash = found
        self._participants.grant_staff(command.pseudo)
        self._validate_account.execute(
            ValidateAccountCommand(participant_id=person.id, now=command.now)
        )
