import uuid
from datetime import UTC, datetime, timedelta

import pytest

from domain.karaoke.entities.password_reset_token_entity import PasswordResetToken
from domain.karaoke.entities.reset_limit_state_entity import ResetLimitState
from domain.karaoke.exceptions.participant_exceptions import InvalidEmail
from domain.karaoke.exceptions.password_reset_exceptions import (
    ResetLimitReached,
    ResetTooSoon,
)
from domain.karaoke.rules.password_reset_rules import (
    RESET_LIFETIME,
    RESET_WAIT,
    RESET_WINDOW,
    RESETS_PER_WINDOW,
    check_can_request_reset,
    hash_reset_token,
    is_reset_expired,
    new_reset_token,
    normalise_email,
    record_reset_request,
)

START = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def test_new_reset_token_is_long_and_url_safe():
    token_value = new_reset_token()

    assert len(token_value) >= 43
    assert set(token_value) <= set(
        "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_"
    )


def test_two_new_reset_tokens_differ():
    assert new_reset_token() != new_reset_token()


def test_token_hash_is_a_64_character_hex_digest_that_is_not_the_token():
    token_value = new_reset_token()

    digest = hash_reset_token(token_value)

    assert len(digest) == 64
    assert set(digest) <= set("0123456789abcdef")
    assert digest != token_value
    assert digest == hash_reset_token(token_value)


def token(created_at: datetime) -> PasswordResetToken:
    return PasswordResetToken(
        participant_id=uuid.uuid4(),
        token_hash="hashed",
        created_at=created_at,
    )


def requests_at(*moments: datetime) -> ResetLimitState:
    """The state after one request at each moment, in order. Each call is checked first."""
    state = ResetLimitState()
    for moment in moments:
        check_can_request_reset(state, now=moment)
        state = record_reset_request(state, now=moment)
    return state


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("marie@example.com", "marie@example.com"),
        ("  Marie@Example.COM  ", "marie@example.com"),
        ("marie@example.com\n", "marie@example.com"),
    ],
)
def test_normalise_email_strips_and_lowercases(raw: str, expected: str) -> None:
    assert normalise_email(raw) == expected


@pytest.mark.parametrize(
    "raw",
    ["marie @example.com", "marie@\nexample.com", "marie@example\r.com", "marie", ""],
)
def test_normalise_email_refuses_a_malformed_address(raw: str) -> None:
    with pytest.raises(InvalidEmail):
        normalise_email(raw)


def test_wait_between_two_requests_is_one_minute() -> None:
    assert timedelta(seconds=60) == RESET_WAIT


def test_first_request_is_always_allowed() -> None:
    check_can_request_reset(ResetLimitState(), now=START)


def test_request_is_refused_just_before_the_wait_ends() -> None:
    state = requests_at(START)

    with pytest.raises(ResetTooSoon) as caught:
        check_can_request_reset(state, now=START + RESET_WAIT - timedelta(seconds=1))

    assert caught.value.retry_at == START + RESET_WAIT


def test_request_is_allowed_exactly_when_the_wait_ends() -> None:
    state = requests_at(START)

    check_can_request_reset(state, now=START + RESET_WAIT)


def test_requests_per_window_is_five() -> None:
    assert RESETS_PER_WINDOW == 5
    assert timedelta(hours=24) == RESET_WINDOW


def test_request_is_allowed_with_one_request_left_in_the_window() -> None:
    state = requests_at(*(START + RESET_WAIT * i for i in range(RESETS_PER_WINDOW - 1)))

    check_can_request_reset(state, now=START + RESET_WAIT * RESETS_PER_WINDOW)


def test_request_is_refused_once_the_window_limit_is_reached() -> None:
    state = requests_at(*(START + RESET_WAIT * i for i in range(RESETS_PER_WINDOW)))

    with pytest.raises(ResetLimitReached):
        check_can_request_reset(state, now=START + RESET_WAIT * RESETS_PER_WINDOW)


def test_window_is_still_open_just_before_twenty_four_hours() -> None:
    state = requests_at(*(START + RESET_WAIT * i for i in range(RESETS_PER_WINDOW)))

    with pytest.raises(ResetLimitReached):
        check_can_request_reset(state, now=START + RESET_WINDOW - timedelta(seconds=1))


def test_window_is_over_at_twenty_four_hours_and_the_count_starts_again() -> None:
    state = requests_at(*(START + RESET_WAIT * i for i in range(RESETS_PER_WINDOW)))
    later = START + RESET_WINDOW

    check_can_request_reset(state, now=later)
    fresh = record_reset_request(state, now=later)

    assert fresh.count == 1
    assert fresh.window_started_at == later


def test_recording_inside_an_open_window_keeps_its_start() -> None:
    state = requests_at(START, START + RESET_WAIT)

    assert state.window_started_at == START
    assert state.count == 2
    assert state.last_requested_at == START + RESET_WAIT


def test_link_lasts_thirty_minutes() -> None:
    assert timedelta(minutes=30) == RESET_LIFETIME


def test_link_is_still_good_just_before_thirty_minutes() -> None:
    assert not is_reset_expired(token(START + timedelta(seconds=1) - RESET_LIFETIME), START)


def test_link_is_expired_at_thirty_minutes() -> None:
    assert is_reset_expired(token(START - RESET_LIFETIME), START)
