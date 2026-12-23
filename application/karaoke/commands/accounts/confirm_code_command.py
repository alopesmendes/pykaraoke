import uuid
from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class ConfirmCodeCommand:
    participant_id: uuid.UUID
    # Hidden from repr, so a log line that prints the command never shows the code.
    code: str = field(repr=False)
    now: datetime
