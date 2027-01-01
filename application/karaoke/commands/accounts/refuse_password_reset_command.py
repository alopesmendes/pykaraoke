import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class RefusePasswordResetCommand:
    participant_id: uuid.UUID
