import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class BanParticipantCommand:
    participant_id: uuid.UUID
    event_id: uuid.UUID | None
    now: datetime
