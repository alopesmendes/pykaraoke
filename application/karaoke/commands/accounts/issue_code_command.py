import uuid
from dataclasses import dataclass, field
from datetime import datetime

from domain.karaoke.entities.verification_channel_entity import VerificationChannel


@dataclass(frozen=True)
class IssueCodeCommand:
    participant_id: uuid.UUID
    channel: VerificationChannel
    # Hidden from repr, so a log line that prints the command never shows the contact.
    contact: str = field(repr=False)
    now: datetime
