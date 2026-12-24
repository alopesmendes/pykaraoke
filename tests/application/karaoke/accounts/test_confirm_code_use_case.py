import uuid
from datetime import UTC, datetime, timedelta

import pytest

from application.karaoke.commands.accounts.confirm_code_command import ConfirmCodeCommand
from application.karaoke.commands.accounts.issue_code_command import IssueCodeCommand
from application.karaoke.use_cases.accounts import issue_code_use_case
from application.karaoke.use_cases.accounts.confirm_code_use_case import ConfirmCodeUseCase
from application.karaoke.use_cases.accounts.issue_code_use_case import IssueCodeUseCase
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.entities.verification_code_entity import MAX_FAILED_TRIES, VerificationCode
from domain.karaoke.exceptions.participant_exceptions import (
    InvalidValidationCode,
    ParticipantNotFound,
)
from domain.karaoke.exceptions.verification_exceptions import AlreadyVerified

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)
MINUTE = timedelta(minutes=1)
CODE = "123456"
WRONG = "654321"


@pytest.fixture(autouse=True)
def fixed_code(monkeypatch):
    monkeypatch.setattr(issue_code_use_case, "new_code", lambda: CODE)


def add_person(participants, pseudo, *, verified_at=None):
    person = Participant(
        id=uuid.uuid4(),
        fullname=pseudo.title(),
        pseudo=pseudo,
        created_at=NOW,
        verified_at=verified_at,
    )
    participants.add_with_password(person, "hash")
    return person


def verified_at(participants, person):
    return participants.get_many([person.id])[person.id].verified_at


@pytest.fixture
def marie(participants):
    return add_person(participants, "marie")


@pytest.fixture
def send(participants, codes, hasher):
    use_case = IssueCodeUseCase(participants, codes, hasher, [VerificationChannel.EMAIL])

    def _send(person, *, now=NOW):
        return use_case.execute(
            IssueCodeCommand(
                participant_id=person.id,
                channel=VerificationChannel.EMAIL,
                contact="marie@example.com",
                now=now,
            )
        )

    return _send


@pytest.fixture
def confirm(participants, codes, hasher):
    use_case = ConfirmCodeUseCase(participants, codes, hasher)

    def _confirm(person, *, code=CODE, now=NOW + MINUTE):
        use_case.execute(ConfirmCodeCommand(participant_id=person.id, code=code, now=now))

    return _confirm


def test_the_right_code_verifies_the_account(marie, participants, send, confirm):
    send(marie)

    confirm(marie, now=NOW + MINUTE)

    assert verified_at(participants, marie) == NOW + MINUTE


def test_a_wrong_code_is_refused_and_counted(marie, participants, codes, send, confirm):
    send(marie)

    with pytest.raises(InvalidValidationCode):
        confirm(marie, code=WRONG)

    assert codes.rows[0].failed_tries == 1
    assert verified_at(participants, marie) is None


def test_the_code_dies_after_the_try_limit_even_for_the_right_code(
    marie, participants, codes, send, confirm
):
    send(marie)
    for _ in range(MAX_FAILED_TRIES):
        with pytest.raises(InvalidValidationCode):
            confirm(marie, code=WRONG)

    with pytest.raises(InvalidValidationCode):
        confirm(marie, code=CODE)

    assert codes.rows[0].failed_tries == MAX_FAILED_TRIES
    assert verified_at(participants, marie) is None


def test_the_last_allowed_try_can_be_the_right_one(marie, participants, send, confirm):
    send(marie)
    for _ in range(MAX_FAILED_TRIES - 1):
        with pytest.raises(InvalidValidationCode):
            confirm(marie, code=WRONG)

    confirm(marie, code=CODE)

    assert verified_at(participants, marie) is not None


def test_a_code_works_until_ten_minutes_after_it_was_sent(marie, participants, send, confirm):
    send(marie)

    confirm(marie, now=NOW + timedelta(minutes=9, seconds=59))

    assert verified_at(participants, marie) is not None


def test_a_code_ten_minutes_old_is_refused_and_no_try_is_spent(marie, codes, send, confirm):
    send(marie)

    with pytest.raises(InvalidValidationCode):
        confirm(marie, now=NOW + timedelta(minutes=10))

    assert codes.rows[0].failed_tries == 0


def test_an_account_with_no_code_is_refused(marie, confirm):
    with pytest.raises(InvalidValidationCode):
        confirm(marie)


@pytest.mark.parametrize("typed", ["", "12345", "1234567", "12a456"])
def test_a_code_of_the_wrong_shape_is_refused_and_no_try_is_spent(
    marie, codes, send, confirm, typed
):
    send(marie)

    with pytest.raises(InvalidValidationCode):
        confirm(marie, code=typed)

    assert codes.rows[0].failed_tries == 0


def test_only_the_newest_code_works(marie, participants, monkeypatch, send, confirm):
    monkeypatch.setattr(issue_code_use_case, "new_code", lambda: "111111")
    send(marie, now=NOW)
    monkeypatch.setattr(issue_code_use_case, "new_code", lambda: "222222")
    send(marie, now=NOW + 2 * MINUTE)

    with pytest.raises(InvalidValidationCode):
        confirm(marie, code="111111", now=NOW + 3 * MINUTE)
    confirm(marie, code="222222", now=NOW + 3 * MINUTE)

    assert verified_at(participants, marie) is not None


def test_the_last_code_still_works_when_no_resend_is_left(marie, participants, send, confirm):
    for minutes in range(4):
        send(marie, now=NOW + minutes * MINUTE)

    confirm(marie, now=NOW + 4 * MINUTE)

    assert verified_at(participants, marie) is not None


def test_a_verified_account_is_refused(participants, confirm):
    ana = add_person(participants, "ana", verified_at=NOW)

    with pytest.raises(AlreadyVerified):
        confirm(ana)


def test_an_unknown_participant_is_refused(confirm):
    ghost = Participant(id=uuid.uuid4(), fullname="Nobody", pseudo="ghost", created_at=NOW)

    with pytest.raises(ParticipantNotFound):
        confirm(ghost)


def test_confirming_deletes_day_old_codes_of_verified_accounts_only(
    marie, participants, codes, send, confirm
):
    ana = add_person(participants, "ana", verified_at=NOW - timedelta(days=2))
    bob = add_person(participants, "bob")
    old, recent = NOW - timedelta(days=2), NOW - timedelta(hours=1)
    for person, sent_at in [(ana, old), (ana, recent), (bob, old)]:
        codes.add(
            VerificationCode(
                participant_id=person.id,
                channel=VerificationChannel.EMAIL,
                code_hash="h",
                sent_at=sent_at,
            )
        )
    send(marie)

    confirm(marie)

    kept = {(row.participant_id, row.sent_at) for row in codes.rows}
    assert kept == {(ana.id, recent), (bob.id, old), (marie.id, NOW)}
