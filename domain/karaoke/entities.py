import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.exceptions import InvalidParticipantData

FULLNAME_MAX_LENGTH = 120
PSEUDO_MAX_LENGTH = 60
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128


@dataclass(frozen=True)
class Participant:
    id: uuid.UUID
    fullname: str
    pseudo: str
    created_at: datetime

    def __post_init__(self) -> None:
        if len(self.fullname) > FULLNAME_MAX_LENGTH:
            raise InvalidParticipantData("fullname is too long")
        if len(self.pseudo) > PSEUDO_MAX_LENGTH:
            raise InvalidParticipantData("pseudo is too long")


def check_password_length(password: str) -> None:
    if len(password) < PASSWORD_MIN_LENGTH:
        raise InvalidParticipantData("password is too short")
    if len(password) > PASSWORD_MAX_LENGTH:
        raise InvalidParticipantData("password is too long")


def check_password_strength(password: str) -> None:
    """Require an uppercase letter, a lowercase letter, a digit and a special character.

    Anything that is not a letter or a digit counts as special, spaces included.
    """
    if not any(c.isupper() for c in password):
        raise InvalidParticipantData("password needs an uppercase letter")
    if not any(c.islower() for c in password):
        raise InvalidParticipantData("password needs a lowercase letter")
    if not any(c.isdigit() for c in password):
        raise InvalidParticipantData("password needs a digit")
    if all(c.isalnum() for c in password):
        raise InvalidParticipantData("password needs a special character")
