import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class PendingResetRequestResult:
    """What the admin sees of a pending reset request, and what accept or refuse acts on."""

    participant_id: uuid.UUID
    pseudo: str
    fullname: str
    email: str
    created_at: datetime
