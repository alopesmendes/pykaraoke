import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class GetUserDetailQuery:
    participant_id: uuid.UUID
