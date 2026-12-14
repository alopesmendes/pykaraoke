class KaraokeError(Exception):
    """Base for every domain error, so callers can catch them all at once."""


class InvalidParticipantData(KaraokeError):
    """A participant field breaks a business rule (length)."""


class PseudoTaken(KaraokeError):
    """Another participant already uses this pseudo."""


class InvalidCredentials(KaraokeError):
    """Pseudo or password is wrong. Never says which."""
