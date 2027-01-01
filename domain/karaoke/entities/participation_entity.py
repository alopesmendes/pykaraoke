import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from domain.karaoke.exceptions.participation_exceptions import InvalidInvites

# A Google Forms response id is about 75 characters; 128 leaves room.
RESPONSE_ID_MAX_LENGTH = 128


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
class Participation:
    id: uuid.UUID
    event_id: uuid.UUID
    participant_id: uuid.UUID
    intent: Intent
    placement: Placement
    invites: int
    signed_up_at: datetime
    # The Google Form response this row came from, set by the guest import. Empty for a sign-up.
    response_id: str = ""

    def __post_init__(self) -> None:
        if self.invites < 0:
            raise InvalidInvites("invites cannot be negative")
