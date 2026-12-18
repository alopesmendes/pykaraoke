from dataclasses import dataclass

from application.karaoke.ports.security.token_issuer import TokenPair
from domain.karaoke.entities.participant_entity import Participant


@dataclass(frozen=True)
class SignUpResult:
    participant: Participant
    tokens: TokenPair
