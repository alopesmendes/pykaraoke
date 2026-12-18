import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ListDuetInboxQuery:
    event_id: uuid.UUID
    owner_id: uuid.UUID
    now: datetime
