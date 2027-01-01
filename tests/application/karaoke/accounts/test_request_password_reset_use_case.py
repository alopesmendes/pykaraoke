import uuid
from datetime import UTC, datetime

import pytest

from application.karaoke.commands.accounts.request_password_reset_command import (
    RequestPasswordResetCommand,
)
from application.karaoke.use_cases.accounts.request_password_reset_use_case import (
    RequestPasswordResetUseCase,
)
from domain.karaoke.entities.ban_entity import Ban
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.entities.reset_limit_state_entity import ResetLimitState
from domain.karaoke.exceptions.participant_exceptions import InvalidEmail
from domain.karaoke.rules.password_reset_rules import RESET_WAIT, RESETS_PER_WINDOW

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


@pytest.fixture
def marie(participants):
    person = Participant(id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=NOW)
    participants.add_with_password(person, "hash")
    return person


@pytest.fixture
def use_case(participants, bans, reset_requests):
    return RequestPasswordResetUseCase(participants, bans, reset_requests)


def request(pseudo="marie", email="Marie@Example.com", language="fr", now=NOW):
    return RequestPasswordResetCommand(pseudo=pseudo, email=email, language=language, now=now)


def test_a_known_pseudo_gets_one_pending_request_with_the_normalised_email(
    use_case, marie, reset_requests
):
    use_case.execute(request())

    pending = reset_requests.pending_for(marie.id)
    assert pending.pseudo == "marie"
    assert pending.email == "marie@example.com"
    assert pending.language == "fr"
    assert pending.created_at == NOW


def test_a_request_moves_the_account_counter_on(use_case, marie, participants):
    use_case.execute(request())

    assert participants.get_many([marie.id])[marie.id].reset_limit == ResetLimitState(
        last_requested_at=NOW, window_started_at=NOW, count=1
    )


def test_the_account_is_locked_before_its_counter_is_read(use_case, marie, participants):
    use_case.execute(request())

    assert participants.locked == [marie.id]


def test_an_unknown_pseudo_saves_nothing_and_answers_nothing(
    use_case, participants, reset_requests
):
    result = use_case.execute(request(pseudo="nobody"))

    assert result is None
    assert reset_requests.count() == 0
    assert participants.locked == []


def test_a_globally_banned_account_saves_nothing(use_case, marie, bans, reset_requests):
    bans.add(Ban(participant_id=marie.id, event_id=None, created_at=NOW))

    result = use_case.execute(request())

    assert result is None
    assert reset_requests.count() == 0


def test_a_second_request_within_the_wait_is_refused_silently(
    use_case, marie, reset_requests, participants
):
    use_case.execute(request())
    counter = participants.get_many([marie.id])[marie.id].reset_limit

    result = use_case.execute(request(email="other@example.com", now=NOW + RESET_WAIT / 2))

    assert result is None
    assert reset_requests.pending_for(marie.id).email == "marie@example.com"
    assert participants.get_many([marie.id])[marie.id].reset_limit == counter


def test_a_request_after_the_wait_replaces_the_pending_one(use_case, marie, reset_requests):
    use_case.execute(request())

    use_case.execute(request(email="other@example.com", now=NOW + RESET_WAIT))

    assert reset_requests.count() == 1
    assert reset_requests.pending_for(marie.id).email == "other@example.com"


def test_a_request_past_the_day_limit_is_refused_silently(use_case, marie, reset_requests):
    for i in range(RESETS_PER_WINDOW):
        use_case.execute(request(now=NOW + RESET_WAIT * i))
    later = NOW + RESET_WAIT * RESETS_PER_WINDOW

    result = use_case.execute(request(email="other@example.com", now=later))

    assert result is None
    assert reset_requests.pending_for(marie.id).email == "marie@example.com"


def test_a_malformed_email_is_refused_before_anything_is_looked_up(use_case, marie, reset_requests):
    with pytest.raises(InvalidEmail):
        use_case.execute(request(email="marie @example.com"))

    assert reset_requests.count() == 0


def test_the_answer_is_the_same_for_every_refusal(use_case, marie, bans):
    answers = [use_case.execute(request(pseudo="nobody"))]
    bans.add(Ban(participant_id=marie.id, event_id=None, created_at=NOW))
    answers.append(use_case.execute(request()))

    assert answers == [None, None]
