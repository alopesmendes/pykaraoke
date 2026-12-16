from domain.karaoke.exceptions.base_exceptions import KaraokeError


class DuetRequestNotFound(KaraokeError):
    """No duet request with this id for this event."""


class DuetAlreadyRequested(KaraokeError):
    """This singer already asked to sing this song together."""


class CannotDuetOwnSong(KaraokeError):
    """The owner already sings their own song."""


class InvalidDuetAnswer(KaraokeError):
    """A duet can only be accepted or declined."""
