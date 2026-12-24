from dataclasses import dataclass, field
from datetime import datetime

from domain.karaoke.entities.verification_channel_entity import VerificationChannel


@dataclass(frozen=True)
class IssuedCode:
    """The plain code, to be sent once. It is never stored, and it is hidden from repr."""

    code: str = field(repr=False)
    channel: VerificationChannel
    expires_at: datetime
    resends_left: int
