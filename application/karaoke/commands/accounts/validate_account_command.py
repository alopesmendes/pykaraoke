import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ValidateAccountCommand:
    participant_id: uuid.UUID
    now: datetime
