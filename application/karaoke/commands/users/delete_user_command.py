import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class DeleteUserCommand:
    participant_id: uuid.UUID
    caller_id: uuid.UUID
