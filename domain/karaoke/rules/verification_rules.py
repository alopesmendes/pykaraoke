import re
import secrets
from datetime import datetime, timedelta

from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.entities.verification_code_entity import VerificationCode
from domain.karaoke.exceptions.participant_exceptions import (
    InvalidEmail,
    InvalidPhoneNumber,
    InvalidValidationCode,
)
from domain.karaoke.exceptions.verification_exceptions import (
    CodeTooSoon,
    NoResendLeft,
    SiteLimitReached,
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

CODE_LIFETIME = timedelta(minutes=10)
RESEND_WAIT = timedelta(seconds=60)
MAX_CODES = 4  # the first code and three re-sends
SITE_WINDOW = timedelta(hours=24)
SITE_DAILY_LIMITS = {VerificationChannel.EMAIL: 100, VerificationChannel.SMS: 20}


def check_email(email: str) -> None:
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


def new_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def check_can_issue(
    issued: list[VerificationCode], *, channel: VerificationChannel, now: datetime, sent_today: int
) -> None:
    """`issued` holds every code of the participant, oldest first."""
    if len(issued) >= MAX_CODES:
        raise NoResendLeft()
    if issued and now < issued[-1].sent_at + RESEND_WAIT:
        raise CodeTooSoon(issued[-1].sent_at + RESEND_WAIT)
    if sent_today >= SITE_DAILY_LIMITS[channel]:
        raise SiteLimitReached()


def resends_left(codes_sent: int) -> int:
    """Re-sends still possible once `codes_sent` codes went out. The first code is not a re-send."""
    return max(MAX_CODES - max(codes_sent, 1), 0)


def is_expired(code: VerificationCode, now: datetime) -> bool:
    return now >= code.sent_at + CODE_LIFETIME
