from datetime import datetime

from domain.karaoke.exceptions.base_exceptions import KaraokeError


class InvalidPasswordResetToken(KaraokeError):
    """A stored reset link breaks an invariant of the entity. Corrupt data, not a typed link."""


class InvalidPasswordResetRequest(KaraokeError):
    """A stored reset request breaks an invariant of the entity. Corrupt data, not typed input."""


class InvalidResetLimit(KaraokeError):
    """A stored reset counter breaks an invariant of its entity. Corrupt data, not typed input."""


class ResetTooSoon(KaraokeError):
    """A reset link was sent less than a minute ago. `retry_at` is the earliest the next may go."""

    def __init__(self, retry_at: datetime) -> None:
        super().__init__(retry_at)
        self.retry_at = retry_at


class ResetLimitReached(KaraokeError):
    """Too many reset links for this account in the last 24 hours."""


class InvalidResetLink(KaraokeError):
    """The link is unknown, already used, or expired. The same answer for all three."""


class ResetRequestNotFound(KaraokeError):
    """The admin accepts or refuses a request that is not pending any more."""


class ResetLinkUnavailable(KaraokeError):
    """Reset emails are off: no Brevo key is set and DEBUG is off. Nothing was sent."""


class ResetLinkNotSent(KaraokeError):
    """The email provider did not take the reset link. The request is kept for a retry.

    The message never holds the address or the link.
    """
