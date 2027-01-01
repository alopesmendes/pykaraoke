from domain.karaoke.exceptions.base_exceptions import KaraokeError


class InvalidParticipantData(KaraokeError):
    """A participant field breaks a business rule (length)."""


class PseudoTaken(KaraokeError):
    """Another participant already uses this pseudo."""


class GuestNotFound(KaraokeError):
    """No guest has this pseudo, or the guest cannot sign in (banned). Never says which."""


class InvalidValidationCode(KaraokeError):
    """A validation code is wrong: its typed format, or a stored field that breaks its rule."""


class InvalidCredentials(KaraokeError):
    """Pseudo or password is wrong. Never says which."""


class ParticipantNotFound(KaraokeError):
    """The token names a participant who no longer exists."""


class UserNotFound(KaraokeError):
    """No participant has this id. Raised for an admin looking a user up."""


class CannotDeleteSelf(KaraokeError):
    """An admin cannot delete their own account."""


class CannotDeleteStaff(KaraokeError):
    """An admin account cannot be deleted. Remove the role on the server first."""


class InvalidEmail(KaraokeError):
    """An email address is not valid."""


class InvalidPhoneNumber(KaraokeError):
    """A phone number is not valid."""
