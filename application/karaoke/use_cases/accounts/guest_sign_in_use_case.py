"""A guest signs in with their pseudo only. There is no password to check."""

from application.karaoke.commands.accounts.guest_sign_in_command import GuestSignInCommand
from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.security.token_issuer import TokenIssuer, TokenPair
from domain.karaoke.exceptions.participant_exceptions import GuestNotFound


class GuestSignInUseCase:
    def __init__(
        self,
        participants: ParticipantRepository,
        issuer: TokenIssuer,
        bans: BanRepository,
    ):
        self._participants = participants
        self._issuer = issuer
        self._bans = bans

    def execute(self, command: GuestSignInCommand) -> TokenPair:
        guest = self._participants.find_guest_by_pseudo(command.pseudo)
        # A banned guest gets the same answer as an unknown pseudo.
        if guest is None or self._bans.is_globally_banned(guest.id):
            raise GuestNotFound(command.pseudo)
        return self._issuer.issue(guest.id)
