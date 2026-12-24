import uuid
from datetime import UTC, datetime, timedelta

import pytest

from application.karaoke.queries.accounts.get_verification_status_query import (
    GetVerificationStatusQuery,
)
from application.karaoke.use_cases.accounts.get_verification_status_use_case import (
    GetVerificationStatusUseCase,
)
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.entities.verification_code_entity import VerificationCode
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


@pytest.fixture
def marie(participants):
    person = Participant(id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=NOW)
    participants.add_with_password(person, "hash")
    return person


def send(codes, person, sent_at):
    codes.add(
        VerificationCode(
            participant_id=person.id,
            channel=VerificationChannel.EMAIL,
            code_hash="h",
            sent_at=sent_at,
            failed_tries=0,
        )
    )


def status(participants, codes, person, now=NOW):
    return GetVerificationStatusUseCase(participants, codes).execute(
        GetVerificationStatusQuery(participant_id=person.id, now=now)
    )


def test_with_no_code_both_dates_are_empty_and_every_resend_is_left(participants, codes, marie):
    result = status(participants, codes, marie)

    assert result.expires_at is None
    assert result.resend_at is None
    assert result.resends_left == 3


def test_a_live_code_gives_its_expiry_and_the_time_of_the_next_resend(participants, codes, marie):
    send(codes, marie, NOW)

    result = status(participants, codes, marie, now=NOW + timedelta(minutes=2))

    assert result.expires_at == NOW + timedelta(minutes=10)
    assert result.resend_at == NOW + timedelta(seconds=60)
    assert result.resends_left == 3


def test_an_expired_code_leaves_both_dates_empty_but_still_counts(participants, codes, marie):
    send(codes, marie, NOW)

    result = status(participants, codes, marie, now=NOW + timedelta(minutes=10))

    assert result.expires_at is None
    assert result.resend_at is None
    assert result.resends_left == 3


def test_only_the_newest_code_decides_and_each_code_uses_a_resend(participants, codes, marie):
    send(codes, marie, NOW)
    send(codes, marie, NOW + timedelta(minutes=5))

    result = status(participants, codes, marie, now=NOW + timedelta(minutes=6))

    assert result.expires_at == NOW + timedelta(minutes=15)
    assert result.resends_left == 2


def test_with_every_code_used_no_resend_is_left(participants, codes, marie):
    for minute in range(4):
        send(codes, marie, NOW + timedelta(minutes=minute))

    assert status(participants, codes, marie).resends_left == 0


def test_an_unknown_participant_is_refused(participants, codes):
    stranger = Participant(id=uuid.uuid4(), fullname="No One", pseudo="none", created_at=NOW)

    with pytest.raises(ParticipantNotFound):
        status(participants, codes, stranger)
