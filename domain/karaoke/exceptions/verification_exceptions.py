from datetime import datetime

from domain.karaoke.exceptions.base_exceptions import KaraokeError


class InvalidVerificationCode(KaraokeError):
    """A stored code breaks an invariant of the entity. Corrupt data, not a typed code."""


class AlreadyVerified(KaraokeError):
    """The account is already verified, so there is no code to send."""


class NoResendLeft(KaraokeError):
    """The first code and its three re-sends are used up. Only an admin can verify the account."""


class CodeTooSoon(KaraokeError):
    """A code was sent less than a minute ago. `retry_at` is the earliest the next one may go"""

    def __init__(self, retry_at: datetime) -> None:
        super().__init__(retry_at)
        self.retry_at = retry_at


class CodeNotSent(KaraokeError):
    """The provider did not take the code. It still counts as sent: a timeout may have delivered it.

    The message never holds the contact or the code.
    """


class ChannelUnavailable(KaraokeError):
    """The channel is off on this site: no key is set, or it is not built yet. Nothing was saved."""


class SiteLimitReached(KaraokeError):
    """Too many codes went out today for the whole site. Try again later, or ask an admin."""
