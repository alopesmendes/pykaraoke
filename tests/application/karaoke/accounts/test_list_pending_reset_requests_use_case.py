import uuid
from datetime import UTC, datetime

from application.karaoke.commands.accounts.request_password_reset_command import (
    RequestPasswordResetCommand,
)
from application.karaoke.use_cases.accounts.list_pending_reset_requests_use_case import (
    ListPendingResetRequestsUseCase,
)
from application.karaoke.use_cases.accounts.request_password_reset_use_case import (
    RequestPasswordResetUseCase,
)
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.rules.password_reset_rules import RESET_WAIT

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def add_person(participants, pseudo, fullname):
    person = Participant(id=uuid.uuid4(), fullname=fullname, pseudo=pseudo, created_at=NOW)
    participants.add_with_password(person, "hash")
    return person


def ask(use_case, pseudo, email, now):
    use_case.execute(
        RequestPasswordResetCommand(pseudo=pseudo, email=email, language="fr", now=now)
    )


def test_nobody_is_listed_when_no_request_is_pending(participants, reset_requests):
    rows = ListPendingResetRequestsUseCase(reset_requests, participants).execute()

    assert rows == []


def test_each_pending_request_shows_pseudo_fullname_typed_email_and_time(
    participants, bans, reset_requests
):
    marie = add_person(participants, "marie", "Marie Curie")
    ask(
        RequestPasswordResetUseCase(participants, bans, reset_requests),
        "marie",
        "M@x.fr",
        NOW,
    )

    rows = ListPendingResetRequestsUseCase(reset_requests, participants).execute()

    assert len(rows) == 1
    assert rows[0].participant_id == marie.id
    assert rows[0].pseudo == "marie"
    assert rows[0].fullname == "Marie Curie"
    assert rows[0].email == "m@x.fr"
    assert rows[0].created_at == NOW


def test_requests_are_listed_oldest_first(participants, bans, reset_requests):
    add_person(participants, "marie", "Marie Curie")
    add_person(participants, "paul", "Paul Dupont")
    use_case = RequestPasswordResetUseCase(participants, bans, reset_requests)
    ask(use_case, "paul", "paul@x.fr", NOW + RESET_WAIT)
    ask(use_case, "marie", "marie@x.fr", NOW)

    rows = ListPendingResetRequestsUseCase(reset_requests, participants).execute()

    assert [row.pseudo for row in rows] == ["marie", "paul"]


def test_a_replaced_request_is_listed_once_with_its_new_email(participants, bans, reset_requests):
    add_person(participants, "marie", "Marie Curie")
    use_case = RequestPasswordResetUseCase(participants, bans, reset_requests)
    ask(use_case, "marie", "first@x.fr", NOW)
    ask(use_case, "marie", "second@x.fr", NOW + RESET_WAIT)

    rows = ListPendingResetRequestsUseCase(reset_requests, participants).execute()

    assert len(rows) == 1
    assert rows[0].email == "second@x.fr"
    assert rows[0].created_at == NOW + RESET_WAIT
