class KaraokeError(Exception):
    """Base for every domain error, so callers can catch them all at once."""


class InvalidParticipantData(KaraokeError):
    """A participant field breaks a business rule (length)."""


class PseudoTaken(KaraokeError):
    """Another participant already uses this pseudo."""


class InvalidCredentials(KaraokeError):
    """Pseudo or password is wrong. Never says which."""


class InviteOverflow(KaraokeError):
    """The new invite count does not fit in the event's remaining capacity."""


class InvalidInvites(KaraokeError):
    """An invite count is negative."""


class InvalidEvent(KaraokeError):
    """An event breaks a business rule: capacity below 1, or a deadline after the start."""


class EventNotFound(KaraokeError):
    """No event has this id."""


class EventClosed(KaraokeError):
    """The event is over: participants can no longer see or change it."""


class ParticipationNotFound(KaraokeError):
    """The participant has not signed up to this event."""


class AlreadySignedUp(KaraokeError):
    """The participant already signed up to this event."""
