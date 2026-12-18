from domain.karaoke.exceptions.base_exceptions import KaraokeError


class InviteOverflow(KaraokeError):
    """The new invite count does not fit in the event's remaining capacity."""


class InvalidInvites(KaraokeError):
    """An invite count is negative."""


class ParticipationNotFound(KaraokeError):
    """The participant has not signed up to this event."""


class AlreadySignedUp(KaraokeError):
    """The participant already signed up to this event."""
