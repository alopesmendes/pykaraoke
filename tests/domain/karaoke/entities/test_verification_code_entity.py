import uuid
from datetime import UTC, datetime

import pytest

from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.entities.verification_code_entity import MAX_FAILED_TRIES, VerificationCode
from domain.karaoke.exceptions.verification_exceptions import InvalidVerificationCode

SENT_AT = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def code(
    *,
    channel: VerificationChannel = VerificationChannel.EMAIL,
    code_hash: str = "hashed",
    sent_at: datetime = SENT_AT,
    failed_tries: int = 0,
):
    return VerificationCode(
        participant_id=uuid.uuid4(),
        channel=channel,
        code_hash=code_hash,
        sent_at=sent_at,
        failed_tries=failed_tries,
    )


def test_channel_values_are_the_strings_stored_and_sent():
    assert VerificationChannel("email") is VerificationChannel.EMAIL
    assert VerificationChannel("sms") is VerificationChannel.SMS


def test_code_keeps_its_channel_and_hash():
    entity = code(channel=VerificationChannel.SMS, code_hash="abc")

    assert entity.channel is VerificationChannel.SMS
    assert entity.code_hash == "abc"


@pytest.mark.parametrize(
    "broken",
    [
        {"code_hash": ""},
        {"failed_tries": -1},
        {"sent_at": datetime(2027, 1, 1, 12, 0)},
    ],
    ids=["empty hash", "negative tries", "naive sent_at"],
)
def test_code_refuses_an_impossible_state(broken):
    with pytest.raises(InvalidVerificationCode):
        code(**broken)


def test_code_accepts_up_to_the_try_limit_and_no_more():
    assert code(failed_tries=MAX_FAILED_TRIES).failed_tries == MAX_FAILED_TRIES

    with pytest.raises(InvalidVerificationCode):
        code(failed_tries=MAX_FAILED_TRIES + 1)
