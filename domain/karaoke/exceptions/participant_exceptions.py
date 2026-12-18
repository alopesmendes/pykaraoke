from domain.karaoke.exceptions.base_exceptions import KaraokeError


class InvalidParticipantData(KaraokeError):
    """A participant field breaks a business rule (length)."""


class PseudoTaken(KaraokeError):
    """Another participant already uses this pseudo."""


class InvalidCredentials(KaraokeError):
    """Pseudo or password is wrong. Never says which."""


class ParticipantNotFound(KaraokeError):
    """The token names a participant who no longer exists."""
