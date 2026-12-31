from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class RequestPasswordResetCommand:
    pseudo: str
    # Hidden from repr, so a log line that prints the command never shows the address.
    email: str = field(repr=False)
    language: str
    now: datetime
