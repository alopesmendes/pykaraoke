"""Confirm a reset: the link sets the new password, ends every session, and is used up.

Nobody is signed in by this: the person goes to the sign-in page.
"""

from application.karaoke.commands.accounts.confirm_password_reset_command import (
    ConfirmPasswordResetCommand,
)
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.password_reset_token_repository import (
    PasswordResetTokenRepository,
)
from application.karaoke.ports.security.password_hasher import PasswordHasher
from application.karaoke.ports.security.token_issuer import TokenIssuer
from domain.karaoke.exceptions.password_reset_exceptions import InvalidResetLink
from domain.karaoke.rules.account_rules import check_password_length, check_password_strength
from domain.karaoke.rules.password_reset_rules import hash_reset_token, is_reset_expired


class ConfirmPasswordResetUseCase:
    def __init__(
        self,
        tokens: PasswordResetTokenRepository,
        participants: ParticipantRepository,
        hasher: PasswordHasher,
        issuer: TokenIssuer,
    ):
        self._tokens = tokens
        self._participants = participants
        self._hasher = hasher
        self._issuer = issuer

    def execute(self, command: ConfirmPasswordResetCommand) -> None:
        stored = self._tokens.get_by_hash(hash_reset_token(command.token))
        # Unknown, used and expired all give the same answer, so a link reveals nothing.
        if stored is None or stored.used_at is not None or is_reset_expired(stored, command.now):
            raise InvalidResetLink()
        check_password_length(command.password)
        check_password_strength(command.password)
        self._participants.set_password_hash(
            stored.participant_id, self._hasher.hash(command.password)
        )
        self._issuer.revoke_all(stored.participant_id)
        self._tokens.delete_for_participant(stored.participant_id)
