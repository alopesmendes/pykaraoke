import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class SignUpToEventCommand:
    event_id: uuid.UUID
    participant_id: uuid.UUID
    invites: int
    now: datetime
