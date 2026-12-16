"""Password rules."""

from domain.karaoke.exceptions.participant_exceptions import InvalidParticipantData

PASSWORD_MIN_LENGTH = 8


PASSWORD_MAX_LENGTH = 128


def check_password_length(password: str) -> None:
    if len(password) < PASSWORD_MIN_LENGTH:
        raise InvalidParticipantData("password is too short")
    if len(password) > PASSWORD_MAX_LENGTH:
        raise InvalidParticipantData("password is too long")


def check_password_strength(password: str) -> None:
    """Require an uppercase letter, a lowercase letter, a digit and a special character.

    Anything that is not a letter or a digit counts as special, spaces included.
    """
    if not any(c.isupper() for c in password):
        raise InvalidParticipantData("password needs an uppercase letter")
    if not any(c.islower() for c in password):
        raise InvalidParticipantData("password needs a lowercase letter")
    if not any(c.isdigit() for c in password):
        raise InvalidParticipantData("password needs a digit")
    if all(c.isalnum() for c in password):
        raise InvalidParticipantData("password needs a special character")
