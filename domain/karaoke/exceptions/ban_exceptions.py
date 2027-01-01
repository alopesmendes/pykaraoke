from domain.karaoke.exceptions.base_exceptions import KaraokeError


class BannedFromEvent(KaraokeError):
    """The participant is banned from this event and cannot sign up or change anything there."""


class AlreadyBanned(KaraokeError):
    """This participant already has a ban with the same scope."""


class BanNotFound(KaraokeError):
    """There is no ban to lift for this participant and scope."""


class GuestCannotBeBanned(KaraokeError):
    """A guest is cancelled on the sheet ("Annulé"), so a ban does not apply to them."""
