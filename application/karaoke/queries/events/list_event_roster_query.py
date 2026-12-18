import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class ListEventRosterQuery:
    event_id: uuid.UUID
