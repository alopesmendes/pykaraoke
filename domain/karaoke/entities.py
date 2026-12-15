import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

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


class Intent(StrEnum):
    """Set by the participant: are they coming?"""

    GOING = "going"
    NOT_GOING = "not_going"


class Placement(StrEnum):
    """Set by the system at the deadline, and overridable by the admin."""

    ACCEPTED = "accepted"
    WAITING = "waiting"
    REFUSED = "refused"


@dataclass(frozen=True)
class Event:
    id: uuid.UUID
    title: str
    place: str
    starts_at: datetime
    capacity: int
    signup_deadline: datetime


@dataclass(frozen=True)
class Participation:
    id: uuid.UUID
    event_id: uuid.UUID
    participant_id: uuid.UUID
    intent: Intent
    placement: Placement
    invites: int
    signed_up_at: datetime


@dataclass(frozen=True)
class Ban:
    """A ban on a participant. `event_id` None means a global ban, otherwise one event only."""

    participant_id: uuid.UUID
    event_id: uuid.UUID | None
    created_at: datetime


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
