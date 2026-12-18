import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class DuetStatus(StrEnum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"


@dataclass(frozen=True)
class DuetRequest:
    """Another singer asks to sing the song together. The owner answers."""

    id: uuid.UUID
    song_id: uuid.UUID
    requester_id: uuid.UUID
    status: DuetStatus
    created_at: datetime
