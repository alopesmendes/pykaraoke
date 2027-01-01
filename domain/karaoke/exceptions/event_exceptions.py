from domain.karaoke.exceptions.base_exceptions import KaraokeError


class InvalidEvent(KaraokeError):
    """An event breaks a business rule: capacity below 1, or a deadline after the start."""


class EventNotFound(KaraokeError):
    """No event has this id."""


class EventClosed(KaraokeError):
    """The event is over: participants can no longer see or change it."""


class EventStarted(KaraokeError):
    """The event has started, so it can no longer be deleted."""


class CapacityBelowSeatsTaken(KaraokeError):
    """The new capacity is smaller than the seats already taken. The old capacity stays."""
