import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class CheckGlobalBanQuery:
    participant_id: uuid.UUID
