import hashlib
import secrets
from datetime import datetime, timedelta

from domain.karaoke.entities.password_reset_token_entity import PasswordResetToken
from domain.karaoke.entities.reset_limit_state_entity import ResetLimitState
from domain.karaoke.exceptions.password_reset_exceptions import (
    ResetLimitReached,
    ResetTooSoon,
)
from domain.karaoke.rules.verification_rules import check_email

RESET_LIFETIME = timedelta(minutes=30)
RESET_WAIT = timedelta(seconds=60)
RESET_WINDOW = timedelta(hours=24)
RESETS_PER_WINDOW = 5


def new_reset_token() -> str:
    """The secret in the link. Only its hash is ever stored."""
    return secrets.token_urlsafe(32)


def hash_reset_token(token_value: str) -> str:
    # A plain SHA-256 is enough for a long random token. A password hasher is for short secrets.
    return hashlib.sha256(token_value.encode()).hexdigest()


def normalise_email(raw: str) -> str:
    """Strip the spaces around the address, lowercase it, then check the format."""
    email = raw.strip().lower()
    check_email(email)
    return email


def window_is_open(state: ResetLimitState, now: datetime) -> bool:
    return state.window_started_at is not None and now < state.window_started_at + RESET_WINDOW


def check_can_request_reset(state: ResetLimitState, *, now: datetime) -> None:
    if state.last_requested_at is not None and now < state.last_requested_at + RESET_WAIT:
        raise ResetTooSoon(state.last_requested_at + RESET_WAIT)
    if window_is_open(state, now) and state.count >= RESETS_PER_WINDOW:
        raise ResetLimitReached()


def record_reset_request(state: ResetLimitState, *, now: datetime) -> ResetLimitState:
    """The state after one more request. Call it only once `check_can_request_reset` has passed."""
    if window_is_open(state, now):
        return ResetLimitState(
            last_requested_at=now,
            window_started_at=state.window_started_at,
            count=state.count + 1,
        )
    return ResetLimitState(last_requested_at=now, window_started_at=now, count=1)


def is_reset_expired(link: PasswordResetToken, now: datetime) -> bool:
    return now >= link.created_at + RESET_LIFETIME
