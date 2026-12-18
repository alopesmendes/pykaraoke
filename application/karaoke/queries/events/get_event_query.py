import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class GetEventQuery:
    event_id: uuid.UUID
