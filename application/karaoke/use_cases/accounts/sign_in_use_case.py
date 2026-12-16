"""Check a pseudo and a password, and issue tokens."""

from dataclasses import dataclass

from application.karaoke.ports.repositories.ban_repository import BanRepository
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.security.password_hasher import PasswordHasher
from application.karaoke.ports.security.token_issuer import TokenIssuer, TokenPair
from domain.karaoke.exceptions.participant_exceptions import InvalidCredentials


@dataclass(frozen=True)
class SignInCommand:
    pseudo: str
    password: str


class SignInUseCase:
    def __init__(
        self,
        participants: ParticipantRepository,
        hasher: PasswordHasher,
        issuer: TokenIssuer,
        bans: BanRepository,
    ):
        self._participants = participants
        self._hasher = hasher
        self._issuer = issuer
        self._bans = bans

    def execute(self, command: SignInCommand) -> TokenPair:
        found = self._participants.find_by_pseudo(command.pseudo)
        if found is None:
            # Hash anyway, so an unknown pseudo takes as long as a wrong password.
            self._hasher.hash(command.password)
            raise InvalidCredentials("invalid pseudo or password")
        participant, password_hash = found
        if not self._hasher.verify(command.password, password_hash):
            raise InvalidCredentials("invalid pseudo or password")
        # A globally banned person gets the same answer as a wrong password.
        if self._bans.is_globally_banned(participant.id):
            raise InvalidCredentials("invalid pseudo or password")
        return self._issuer.issue(participant.id)
