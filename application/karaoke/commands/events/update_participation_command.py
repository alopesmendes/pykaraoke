import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.entities.participation_entity import Intent


@dataclass(frozen=True)
class UpdateParticipationCommand:
    event_id: uuid.UUID
    participant_id: uuid.UUID
    now: datetime
    intent: Intent | None = None
    invites: int | None = None
