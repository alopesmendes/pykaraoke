import uuid
from datetime import UTC, datetime, timedelta

import pytest

from domain.karaoke.entities.password_reset_token_entity import PasswordResetToken
from domain.karaoke.exceptions.password_reset_exceptions import InvalidPasswordResetToken

CREATED_AT = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def token(**overrides):
    fields = {
        "participant_id": uuid.uuid4(),
        "token_hash": "hashed",
        "created_at": CREATED_AT,
    }
    fields.update(overrides)
    return PasswordResetToken(**fields)


def test_new_token_is_unused():
    entity = token()

    assert entity.used_at is None


def test_token_keeps_its_hash_and_owner():
    owner = uuid.uuid4()

    entity = token(participant_id=owner, token_hash="abc")

    assert entity.participant_id == owner
    assert entity.token_hash == "abc"


def test_token_can_be_marked_used_after_it_was_created():
    entity = token(used_at=CREATED_AT + timedelta(minutes=5))

    assert entity.used_at == CREATED_AT + timedelta(minutes=5)


@pytest.mark.parametrize(
    "broken",
    [
        {"token_hash": ""},
        {"created_at": datetime(2027, 1, 1, 12, 0)},
        {"used_at": datetime(2027, 1, 1, 12, 5)},
        {"used_at": CREATED_AT - timedelta(minutes=1)},
    ],
    ids=["empty hash", "naive created_at", "naive used_at", "used before created"],
)
def test_token_refuses_an_impossible_state(broken):
    with pytest.raises(InvalidPasswordResetToken):
        token(**broken)
