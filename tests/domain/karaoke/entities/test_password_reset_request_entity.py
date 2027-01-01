import uuid
from datetime import UTC, datetime

import pytest

from domain.karaoke.entities.password_reset_request_entity import PasswordResetRequest
from domain.karaoke.exceptions.password_reset_exceptions import InvalidPasswordResetRequest

CREATED_AT = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def request(**overrides):
    fields = {
        "participant_id": uuid.uuid4(),
        "pseudo": "marie",
        "email": "marie@example.com",
        "language": "fr",
        "created_at": CREATED_AT,
    }
    fields.update(overrides)
    return PasswordResetRequest(**fields)


def test_request_keeps_the_pseudo_the_typed_email_and_the_language():
    owner = uuid.uuid4()

    entity = request(participant_id=owner, pseudo="marie", email="marie@example.com", language="ja")

    assert entity.participant_id == owner
    assert entity.pseudo == "marie"
    assert entity.email == "marie@example.com"
    assert entity.language == "ja"


@pytest.mark.parametrize(
    "broken",
    [
        {"pseudo": ""},
        {"email": ""},
        {"language": "en"},
        {"created_at": datetime(2027, 1, 1, 12, 0)},
    ],
    ids=["empty pseudo", "empty email", "unsupported language", "naive created_at"],
)
def test_request_refuses_an_impossible_state(broken):
    with pytest.raises(InvalidPasswordResetRequest):
        request(**broken)
