import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class WithdrawSongsCommand:
    participant_id: uuid.UUID
    now: datetime
    event_id: uuid.UUID | None = None
