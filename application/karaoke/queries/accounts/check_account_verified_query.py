import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class CheckAccountVerifiedQuery:
    participant_id: uuid.UUID
