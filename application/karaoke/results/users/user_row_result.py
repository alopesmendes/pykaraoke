import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class UserRow:
    id: uuid.UUID
    pseudo: str
    fullname: str
    created_at: datetime
    karaoke_count: int
    is_globally_banned: bool
