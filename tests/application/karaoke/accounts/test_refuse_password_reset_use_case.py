import uuid
from datetime import UTC, datetime

import pytest

from application.karaoke.commands.accounts.refuse_password_reset_command import (
    RefusePasswordResetCommand,
)
from application.karaoke.commands.accounts.request_password_reset_command import (
    RequestPasswordResetCommand,
)
from application.karaoke.use_cases.accounts.refuse_password_reset_use_case import (
    RefusePasswordResetUseCase,
)
from application.karaoke.use_cases.accounts.request_password_reset_use_case import (
    RequestPasswordResetUseCase,
)
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.exceptions.password_reset_exceptions import ResetRequestNotFound
from domain.karaoke.rules.password_reset_rules import RESET_WAIT

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


@pytest.fixture
def marie(participants):
    person = Participant(id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=NOW)
    participants.add_with_password(person, "hash")
    return person


@pytest.fixture
def asked(participants, bans, reset_requests, marie):
    RequestPasswordResetUseCase(participants, bans, reset_requests).execute(
        RequestPasswordResetCommand(
            pseudo="marie", email="marie@example.com", language="fr", now=NOW
        )
    )
    return marie


@pytest.fixture
def use_case(reset_requests):
    return RefusePasswordResetUseCase(reset_requests)


def refuse(participant_id):
    return RefusePasswordResetCommand(participant_id=participant_id)


def test_refusing_deletes_the_pending_request(use_case, asked, reset_requests):
    use_case.execute(refuse(asked.id))

    assert reset_requests.pending_for(asked.id) is None


def test_refusing_sends_no_email_and_saves_no_link(use_case, asked, link_sender, reset_tokens):
    use_case.execute(refuse(asked.id))

    assert link_sender.count() == 0
    assert reset_tokens.tokens_for(asked.id) == []


def test_refusing_a_request_that_is_not_pending_fails(use_case, marie, link_sender):
    with pytest.raises(ResetRequestNotFound):
        use_case.execute(refuse(marie.id))

    assert link_sender.count() == 0


def test_a_refused_account_still_waits_before_it_asks_again(
    use_case, asked, participants, bans, reset_requests
):
    use_case.execute(refuse(asked.id))

    RequestPasswordResetUseCase(participants, bans, reset_requests).execute(
        RequestPasswordResetCommand(
            pseudo="marie", email="marie@example.com", language="fr", now=NOW + RESET_WAIT / 2
        )
    )

    assert reset_requests.pending_for(asked.id) is None
