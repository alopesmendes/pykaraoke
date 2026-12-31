"""Admin refuses a pending reset: the request is deleted, and nothing is sent."""

from application.karaoke.commands.accounts.refuse_password_reset_command import (
    RefusePasswordResetCommand,
)
from application.karaoke.ports.repositories.password_reset_request_repository import (
    PasswordResetRequestRepository,
)
from domain.karaoke.exceptions.password_reset_exceptions import ResetRequestNotFound


class RefusePasswordResetUseCase:
    def __init__(self, requests: PasswordResetRequestRepository):
        self._requests = requests

    def execute(self, command: RefusePasswordResetCommand) -> None:
        if self._requests.get_pending(command.participant_id) is None:
            raise ResetRequestNotFound(str(command.participant_id))
        # The account's wait and day count are kept: a refusal does not reset them.
        self._requests.delete(command.participant_id)
