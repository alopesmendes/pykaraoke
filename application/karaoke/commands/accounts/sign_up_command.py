from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class SignUpCommand:
    fullname: str
    pseudo: str
    password: str
    now: datetime
