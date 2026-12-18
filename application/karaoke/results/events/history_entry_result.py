import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.entities.participation_entity import Intent, Placement


@dataclass(frozen=True)
class HistoryEntry:
    event_id: uuid.UUID
    title: str
    place: str
    starts_at: datetime
    intent: Intent
    placement: Placement
    invites: int
