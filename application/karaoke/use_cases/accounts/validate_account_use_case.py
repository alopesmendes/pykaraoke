"""An admin vouches for an account, so it is verified without a code."""

from application.karaoke.commands.accounts.validate_account_command import ValidateAccountCommand
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound


class ValidateAccountUseCase:
    def __init__(self, participants: ParticipantRepository):
        self._participants = participants

    def execute(self, command: ValidateAccountCommand) -> None:
        if command.participant_id not in self._participants.get_many([command.participant_id]):
            raise ParticipantNotFound(str(command.participant_id))
        # Nothing to check about the state: an account already verified keeps its first date.
        self._participants.mark_verified(command.participant_id, command.now)
