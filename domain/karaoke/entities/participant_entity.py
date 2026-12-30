import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from domain.karaoke.entities.reset_limit_state_entity import ResetLimitState
from domain.karaoke.exceptions.participant_exceptions import InvalidParticipantData

FULLNAME_MAX_LENGTH = 120


PSEUDO_MAX_LENGTH = 60


class ParticipantRole(StrEnum):
    """The role a participant holds. The value is what is stored and what the token carries."""

    ADMIN = "admin"
    PARTICIPANT = "participant"
    GUEST = "guest"


@dataclass(frozen=True)
class Participant:
    id: uuid.UUID
    fullname: str
    pseudo: str
    created_at: datetime
    verified_at: datetime | None = None
    role: ParticipantRole = ParticipantRole.PARTICIPANT
    reset_limit: ResetLimitState = field(default_factory=ResetLimitState)

    def __post_init__(self) -> None:
        if len(self.fullname) > FULLNAME_MAX_LENGTH:
            raise InvalidParticipantData("fullname is too long")
        if len(self.pseudo) > PSEUDO_MAX_LENGTH:
            raise InvalidParticipantData("pseudo is too long")
