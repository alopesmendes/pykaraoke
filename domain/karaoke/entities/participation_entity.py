import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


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
