import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class UnbanParticipantCommand:
    participant_id: uuid.UUID
    event_id: uuid.UUID | None
