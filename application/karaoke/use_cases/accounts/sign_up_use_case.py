"""Create a participant and sign them in."""

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.security.password_hasher import PasswordHasher
from application.karaoke.ports.security.token_issuer import TokenIssuer, TokenPair
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.rules.account_rules import check_password_length, check_password_strength


@dataclass(frozen=True)
class SignUpCommand:
    fullname: str
    pseudo: str
    password: str


@dataclass(frozen=True)
class SignUpResult:
    participant: Participant
    tokens: TokenPair


class SignUpUseCase:
    def __init__(
        self, participants: ParticipantRepository, hasher: PasswordHasher, issuer: TokenIssuer
    ):
        self._participants = participants
        self._hasher = hasher
        self._issuer = issuer

    def execute(self, command: SignUpCommand) -> SignUpResult:
        check_password_length(command.password)
        check_password_strength(command.password)
        participant = Participant(
            id=uuid.uuid4(),
            fullname=command.fullname,
            pseudo=command.pseudo,
            created_at=datetime.now(UTC),
        )
        self._participants.add_with_password(participant, self._hasher.hash(command.password))
        return SignUpResult(participant=participant, tokens=self._issuer.issue(participant.id))
