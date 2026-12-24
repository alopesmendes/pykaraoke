from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class VerificationStatus:
    """Where an account stands. Both dates are None while no code is live."""

    expires_at: datetime | None
    resend_at: datetime | None
    resends_left: int
