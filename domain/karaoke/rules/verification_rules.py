import re

from domain.karaoke.exceptions.participant_exceptions import (
    InvalidEmail,
    InvalidPhoneNumber,
    InvalidValidationCode,
)

EMAIL_MAX_LENGTH = 254

# One "@", no spaces or line breaks, and a dot in the domain. Loose on purpose:
# the code sent to the address is the real proof that it works.
EMAIL_PATTERN = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")

# A French mobile: 06 or 07 and eight more digits, written as 0... or as +33...
FRENCH_MOBILE_PATTERN = re.compile(r"(?:0|\+33)([67][0-9]{8})")

# The spaces, dots and dashes people type between digits. Removed before matching.
SEPARATORS = re.compile(r"[\s.\-]")

# A typed code: exactly six ASCII digits. [0-9] rather than \d, which also matches other scripts.
CODE_PATTERN = re.compile(r"[0-9]{6}")


def check_email(email) -> None:
    if len(email) > EMAIL_MAX_LENGTH:
        raise InvalidEmail("email is too long")
    if EMAIL_PATTERN.fullmatch(email) is None:
        raise InvalidEmail("email is not valid")


def normalise_phone_number(raw: str) -> str:
    """Return the French mobile as +33 and nine digits, or raise InvalidPhoneNumber."""
    digits = SEPARATORS.sub("", raw)
    match = FRENCH_MOBILE_PATTERN.fullmatch(digits)
    if match is None:
        raise InvalidPhoneNumber()
    return f"+33{match.group(1)}"


def check_code_format(code: str) -> None:
    if CODE_PATTERN.fullmatch(code) is None:
        raise InvalidValidationCode()
