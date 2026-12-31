"""Ask for a password reset: save a pending request for the admin, and say nothing either way."""

from application.karaoke.commands.accounts.request_password_reset_command import (
    RequestPasswordResetCommand,
)
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.password_reset_request_repository import (
    PasswordResetRequestRepository,
)
from domain.karaoke.entities.password_reset_request_entity import PasswordResetRequest
from domain.karaoke.exceptions.password_reset_exceptions import ResetLimitReached, ResetTooSoon
from domain.karaoke.rules.password_reset_rules import (
    check_can_request_reset,
    normalise_email,
    record_reset_request,
)


class RequestPasswordResetUseCase:
    def __init__(
        self,
        participants: ParticipantRepository,
        bans: BanRepository,
        requests: PasswordResetRequestRepository,
    ):
        self._participants = participants
        self._bans = bans
        self._requests = requests

    def execute(self, command: RequestPasswordResetCommand) -> None:
        # A malformed address is refused first: it says nothing about any account.
        email = normalise_email(command.email)
        found = self._participants.find_by_pseudo(command.pseudo)
        if found is None:
            return
        person, _password_hash = found
        if self._bans.is_globally_banned(person.id):
            return
        # Lock the account, then read its counter again: two requests at once then count in turn.
        self._participants.lock(person.id)
        fresh = self._participants.get_many([person.id]).get(person.id)
        if fresh is None:
            return
        try:
            check_can_request_reset(fresh.reset_limit, now=command.now)
        except (ResetTooSoon, ResetLimitReached):
            return
        self._requests.replace_pending(
            PasswordResetRequest(
                participant_id=fresh.id,
                pseudo=fresh.pseudo,
                email=email,
                language=command.language,
                created_at=command.now,
            )
        )
        self._participants.save_reset_limit(
            fresh.id, record_reset_request(fresh.reset_limit, now=command.now)
        )
