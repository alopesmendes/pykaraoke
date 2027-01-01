import uuid
from datetime import UTC, datetime
from urllib.parse import urlsplit

import pytest

from application.karaoke.commands.accounts.accept_password_reset_command import (
    AcceptPasswordResetCommand,
)
from application.karaoke.commands.accounts.request_password_reset_command import (
    RequestPasswordResetCommand,
)
from application.karaoke.use_cases.accounts.accept_password_reset_use_case import (
    AcceptPasswordResetUseCase,
)
from application.karaoke.use_cases.accounts.request_password_reset_use_case import (
    RequestPasswordResetUseCase,
)
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.exceptions.password_reset_exceptions import (
    ResetLinkNotSent,
    ResetRequestNotFound,
)
from domain.karaoke.rules.password_reset_rules import RESET_WAIT, hash_reset_token

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)
RESET_PAGE = "https://karaoke.example/reset-password.html"


@pytest.fixture
def marie(participants):
    person = Participant(id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=NOW)
    participants.add_with_password(person, "hash")
    return person


@pytest.fixture
def use_case(reset_requests, reset_tokens, link_sender):
    return AcceptPasswordResetUseCase(reset_requests, reset_tokens, link_sender, RESET_PAGE)


@pytest.fixture
def asked(participants, bans, reset_requests, marie):
    RequestPasswordResetUseCase(participants, bans, reset_requests).execute(
        RequestPasswordResetCommand(
            pseudo="marie", email="Marie@Example.com", language="ja", now=NOW
        )
    )
    return marie


def accept(participant_id, now=NOW):
    return AcceptPasswordResetCommand(participant_id=participant_id, now=now)


def sent_token(link_sender):
    fragment = urlsplit(link_sender.sent[-1].link).fragment
    return fragment.removeprefix("token=")


def test_the_link_goes_to_the_typed_email_in_the_request_language(use_case, asked, link_sender):
    use_case.execute(accept(asked.id))

    sent = link_sender.sent[-1]
    assert link_sender.count() == 1
    assert sent.email == "marie@example.com"
    assert sent.language == "ja"
    assert sent.link.startswith(RESET_PAGE + "#token=")


def test_only_the_hash_of_the_token_is_stored(use_case, asked, link_sender, reset_tokens):
    use_case.execute(accept(asked.id))

    stored = reset_tokens.tokens_for(asked.id)
    assert len(stored) == 1
    assert stored[0].token_hash == hash_reset_token(sent_token(link_sender))
    assert sent_token(link_sender) not in stored[0].token_hash


def test_the_stored_link_is_unused_and_dated_now(use_case, asked, reset_tokens):
    use_case.execute(accept(asked.id))

    stored = reset_tokens.tokens_for(asked.id)[0]
    assert stored.used_at is None
    assert stored.created_at == NOW


def test_the_request_is_deleted_once_the_link_is_sent(use_case, asked, reset_requests, link_sender):
    use_case.execute(accept(asked.id))

    assert reset_requests.pending_for(asked.id) is None
    assert link_sender.count() == 1


def test_a_later_accepted_request_replaces_the_live_link(
    use_case, asked, participants, bans, reset_requests, reset_tokens
):
    use_case.execute(accept(asked.id))
    first = reset_tokens.tokens_for(asked.id)[0]
    later = NOW + RESET_WAIT
    RequestPasswordResetUseCase(participants, bans, reset_requests).execute(
        RequestPasswordResetCommand(
            pseudo="marie", email="marie@example.com", language="ja", now=later
        )
    )

    use_case.execute(accept(asked.id, now=later))

    stored = reset_tokens.tokens_for(asked.id)
    assert len(stored) == 1
    assert stored[0].token_hash != first.token_hash
    assert stored[0].created_at == later


def test_accepting_a_request_that_is_not_pending_fails_and_sends_nothing(
    use_case, marie, link_sender, reset_tokens
):
    with pytest.raises(ResetRequestNotFound):
        use_case.execute(accept(marie.id))

    assert link_sender.count() == 0
    assert reset_tokens.tokens_for(marie.id) == []


def test_a_provider_failure_keeps_the_request_and_saves_no_link(
    use_case, asked, reset_requests, reset_tokens, link_sender
):
    link_sender.fail_next = True

    with pytest.raises(ResetLinkNotSent):
        use_case.execute(accept(asked.id))

    assert reset_requests.pending_for(asked.id) is not None
    assert reset_tokens.tokens_for(asked.id) == []


def test_the_failure_is_retried_with_the_same_request(use_case, asked, reset_requests, link_sender):
    link_sender.fail_next = True
    with pytest.raises(ResetLinkNotSent):
        use_case.execute(accept(asked.id))

    use_case.execute(accept(asked.id))

    assert link_sender.count() == 1
    assert reset_requests.pending_for(asked.id) is None
