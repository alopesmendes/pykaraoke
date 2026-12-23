from dataclasses import dataclass, field
from datetime import datetime

from domain.karaoke.entities.verification_channel_entity import VerificationChannel


@dataclass(frozen=True)
class IssuedCode:
    """The plain code and the contact to send it to. Neither is stored, both hidden from repr.

    `contact` is checked and normalised: an email as typed, a phone as +33 and nine digits.
    """

    code: str = field(repr=False)
    contact: str = field(repr=False)
    channel: VerificationChannel
    expires_at: datetime
    resend_at: datetime
    resends_left: int
