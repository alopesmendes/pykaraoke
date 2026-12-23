"""Check a typed code, and verify the account when it is the right one."""

from application.karaoke.commands.accounts.confirm_code_command import ConfirmCodeCommand
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.verification_code_repository import (
    VerificationCodeRepository,
)
from application.karaoke.ports.security.password_hasher import PasswordHasher
from domain.karaoke.entities.verification_code_entity import MAX_FAILED_TRIES
from domain.karaoke.exceptions.participant_exceptions import (
    InvalidValidationCode,
    ParticipantNotFound,
)
from domain.karaoke.exceptions.verification_exceptions import AlreadyVerified
from domain.karaoke.rules.verification_rules import SITE_WINDOW, check_code_format, is_expired

# One message for every refusal: wrong, expired, used up and missing look the same from outside.
REFUSED = "invalid code"


class ConfirmCodeUseCase:
    def __init__(
        self,
        participants: ParticipantRepository,
        codes: VerificationCodeRepository,
        hasher: PasswordHasher,
    ):
        self._participants = participants
        self._codes = codes
        self._hasher = hasher

    def execute(self, command: ConfirmCodeCommand) -> None:
        check_code_format(command.code)
        person = self._participants.get_many([command.participant_id]).get(command.participant_id)
        if person is None:
            raise ParticipantNotFound(str(command.participant_id))
        if person.verified_at is not None:
            raise AlreadyVerified()

        issued = self._codes.list_for(command.participant_id)
        # Only the newest code counts: sending a new code replaces the old one.
        if not issued or is_expired(issued[-1], command.now):
            raise InvalidValidationCode(REFUSED)
        newest = issued[-1]
        # Count the try before comparing, in one atomic step, so simultaneous guesses
        # cannot get past the limit.
        if not self._codes.count_try(newest, limit=MAX_FAILED_TRIES):
            raise InvalidValidationCode(REFUSED)
        if not self._hasher.verify(command.code, newest.code_hash):
            raise InvalidValidationCode(REFUSED)

        self._participants.mark_verified(person.id, command.now)
        # The site-wide daily limit counts these rows, so they stay a full day.
        self._codes.delete_verified_before(command.now - SITE_WINDOW)
