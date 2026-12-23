import uuid
from dataclasses import dataclass
from datetime import datetime

from application.karaoke.results.users.user_event_entry_result import UserEventEntry


@dataclass(frozen=True)
class UserDetail:
    id: uuid.UUID
    pseudo: str
    fullname: str
    created_at: datetime
    is_staff: bool
    is_globally_banned: bool
    is_verified: bool
    events: list[UserEventEntry]
