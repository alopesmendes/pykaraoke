from dataclasses import dataclass, field
from datetime import datetime


@dataclass(frozen=True)
class ConfirmPasswordResetCommand:
    token: str = field(repr=False)
    # Hidden from repr, so a log line that prints the command never shows the password.
    password: str = field(repr=False)
    now: datetime
