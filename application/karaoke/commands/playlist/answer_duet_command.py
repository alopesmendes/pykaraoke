import uuid
from dataclasses import dataclass
from datetime import datetime

from domain.karaoke.entities.duet_request_entity import DuetStatus


@dataclass(frozen=True)
class AnswerDuetCommand:
    event_id: uuid.UUID
    request_id: uuid.UUID
    owner_id: uuid.UUID
    status: DuetStatus
    now: datetime
