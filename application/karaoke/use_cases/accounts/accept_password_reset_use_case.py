"""Admin accepts a pending reset: the link is emailed, then the request is deleted."""

import logging

from application.karaoke.commands.accounts.accept_password_reset_command import (
    AcceptPasswordResetCommand,
)
from application.karaoke.ports.gateways.password_reset_link_sender import PasswordResetLinkSender
from application.karaoke.ports.repositories.password_reset_request_repository import (
    PasswordResetRequestRepository,
)
from application.karaoke.ports.repositories.password_reset_token_repository import (
    PasswordResetTokenRepository,
)
from domain.karaoke.entities.password_reset_token_entity import PasswordResetToken
from domain.karaoke.exceptions.password_reset_exceptions import (
    ResetLinkNotSent,
    ResetRequestNotFound,
)
from domain.karaoke.rules.password_reset_rules import hash_reset_token, new_reset_token

logger = logging.getLogger(__name__)


class AcceptPasswordResetUseCase:
    def __init__(
        self,
        requests: PasswordResetRequestRepository,
        tokens: PasswordResetTokenRepository,
        sender: PasswordResetLinkSender,
        reset_page_url: str,
    ):
        self._requests = requests
        self._tokens = tokens
        self._sender = sender
        self._reset_page_url = reset_page_url

    def execute(self, command: AcceptPasswordResetCommand) -> None:
        request = self._requests.get_pending(command.participant_id)
        if request is None:
            raise ResetRequestNotFound(str(command.participant_id))
        token_value = new_reset_token()
        # The token sits in the fragment, so the browser never sends it to a server.
        link = f"{self._reset_page_url}#token={token_value}"
        # Send before saving: a failed send leaves no link behind, and the request stays.
        try:
            self._sender.send(request.email, link, request.language)
        except ResetLinkNotSent:
            logger.warning(
                "Password reset link not sent for participant %s", command.participant_id
            )
            raise
        self._tokens.replace_for_participant(
            PasswordResetToken(
                participant_id=command.participant_id,
                token_hash=hash_reset_token(token_value),
                created_at=command.now,
            )
        )
        self._requests.delete(command.participant_id)
