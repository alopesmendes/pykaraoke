import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from application.karaoke.interfaces import (
    ParticipantRepository,
    PasswordHasher,
    TokenIssuer,
    TokenPair,
)
from domain.karaoke.entities import Participant, check_password_length, check_password_strength
from domain.karaoke.exceptions import InvalidCredentials

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SignUpResult:
    participant: Participant
    tokens: TokenPair


def sign_up(
    participants: ParticipantRepository,
    hasher: PasswordHasher,
    issuer: TokenIssuer,
    *,
    fullname: str,
    pseudo: str,
    password: str,
) -> SignUpResult:
    check_password_length(password)
    check_password_strength(password)
    participant = Participant(
        id=uuid.uuid4(),
        fullname=fullname,
        pseudo=pseudo,
        created_at=datetime.now(UTC),
    )
    participants.add_with_password(participant, hasher.hash(password))
    return SignUpResult(participant=participant, tokens=issuer.issue(participant.id))


def sign_in(
    participants: ParticipantRepository,
    hasher: PasswordHasher,
    issuer: TokenIssuer,
    *,
    pseudo: str,
    password: str,
) -> TokenPair:
    found = participants.find_by_pseudo(pseudo)
    if found is None:
        # Hash anyway, so an unknown pseudo takes as long as a wrong password.
        hasher.hash(password)
        raise InvalidCredentials("invalid pseudo or password")
    participant, password_hash = found
    if not hasher.verify(password, password_hash):
        raise InvalidCredentials("invalid pseudo or password")
    return issuer.issue(participant.id)
