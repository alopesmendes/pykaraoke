from datetime import UTC, datetime

import pytest

from domain.karaoke.entities.reset_limit_state_entity import ResetLimitState
from domain.karaoke.exceptions.password_reset_exceptions import InvalidResetLimit

START = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def test_empty_state_has_no_request_yet():
    state = ResetLimitState()

    assert state.last_requested_at is None
    assert state.window_started_at is None
    assert state.count == 0


def test_state_with_requests_keeps_its_dates_and_count():
    state = ResetLimitState(last_requested_at=START, window_started_at=START, count=2)

    assert state.count == 2
    assert state.window_started_at == START
    assert state.last_requested_at == START


@pytest.mark.parametrize(
    "broken",
    [
        {"count": -1, "last_requested_at": START, "window_started_at": START},
        {"count": 1},
        {"count": 0, "last_requested_at": START, "window_started_at": START},
        {"count": 1, "last_requested_at": START},
        {"count": 1, "window_started_at": START},
        {"count": 1, "last_requested_at": datetime(2027, 1, 1, 12, 0), "window_started_at": START},
    ],
    ids=[
        "negative count",
        "requests without dates",
        "dates without requests",
        "no window start",
        "no last request",
        "naive last request",
    ],
)
def test_state_refuses_an_impossible_state(broken):
    with pytest.raises(InvalidResetLimit):
        ResetLimitState(**broken)
