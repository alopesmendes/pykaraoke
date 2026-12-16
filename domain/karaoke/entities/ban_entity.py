import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Ban:
    """A ban on a participant. `event_id` None means a global ban, otherwise one event only."""

    participant_id: uuid.UUID
    event_id: uuid.UUID | None
    created_at: datetime
