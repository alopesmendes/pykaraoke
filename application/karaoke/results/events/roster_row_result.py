import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.entities.participation_entity import Intent, Placement


@dataclass(frozen=True)
class RosterRow:
    participant_id: uuid.UUID
    pseudo: str
    fullname: str
    intent: Intent
    placement: Placement
    invites: int
    signed_up_at: datetime
