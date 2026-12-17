import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class GetOpenEventQuery:
    event_id: uuid.UUID
    now: datetime
