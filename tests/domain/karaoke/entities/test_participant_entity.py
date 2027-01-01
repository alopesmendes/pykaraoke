import uuid
from dataclasses import fields
from datetime import datetime

import pytest

from domain.karaoke.entities.participant_entity import (
    FULLNAME_MAX_LENGTH,
    PSEUDO_MAX_LENGTH,
    Participant,
)
from domain.karaoke.entities.reset_limit_state_entity import ResetLimitState
from domain.karaoke.exceptions.participant_exceptions import (
    InvalidParticipantData,
    InvalidValidationCode,
)
from domain.karaoke.rules.account_rules import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    check_password_length,
    check_password_strength,
)
from domain.karaoke.rules.verification_rules import check_code_format


def test_participant_has_no_contact_hash():
    # The reset flow keeps no contact on the participant: the admin sees the typed email, once.
    assert "contact_hash" not in {field.name for field in fields(Participant)}


def test_participant_starts_with_an_empty_reset_limit():
    participant = Participant(
        id=uuid.uuid4(),
        fullname="Marie Curie",
        pseudo="marie",
        created_at=datetime.now(),
    )

    assert participant.reset_limit == ResetLimitState()


def test_fullname_at_limit_is_accepted():
    Participant(
        id=uuid.uuid4(),
        fullname="a" * FULLNAME_MAX_LENGTH,
        pseudo="marie",
        created_at=datetime.now(),
    )


def test_fullname_over_limit_is_rejected():
    with pytest.raises(InvalidParticipantData):
        Participant(
            id=uuid.uuid4(),
            fullname="a" * (FULLNAME_MAX_LENGTH + 1),
            pseudo="marie",
            created_at=datetime.now(),
        )


def test_pseudo_at_limit_is_accepted():
    Participant(
        id=uuid.uuid4(),
        fullname="Marie Curie",
        pseudo="a" * PSEUDO_MAX_LENGTH,
        created_at=datetime.now(),
    )


def test_pseudo_over_limit_is_rejected():
    with pytest.raises(InvalidParticipantData):
        Participant(
            id=uuid.uuid4(),
            fullname="Marie Curie",
            pseudo="a" * (PSEUDO_MAX_LENGTH + 1),
            created_at=datetime.now(),
        )


def test_password_at_both_limits_is_accepted():
    check_password_length("a" * PASSWORD_MIN_LENGTH)
    check_password_length("a" * PASSWORD_MAX_LENGTH)


def test_password_under_the_minimum_is_rejected():
    with pytest.raises(InvalidParticipantData):
        check_password_length("a" * (PASSWORD_MIN_LENGTH - 1))


def test_password_over_the_maximum_is_rejected():
    with pytest.raises(InvalidParticipantData):
        check_password_length("a" * (PASSWORD_MAX_LENGTH + 1))


@pytest.mark.parametrize("password", ["Karaoke-night-1", "Ab1!defg", "Ab1 defg"])
def test_password_with_all_four_kinds_is_accepted(password):
    check_password_strength(password)


@pytest.mark.parametrize(
    "password",
    [
        "karaoke-night-1",  # no uppercase
        "KARAOKE-NIGHT-1",  # no lowercase
        "Karaoke-night-x",  # no digit
        "Karaoke1nights",  # no special character
    ],
)
def test_password_missing_one_kind_is_rejected(password):
    with pytest.raises(InvalidParticipantData):
        check_password_strength(password)


@pytest.mark.parametrize("code", ["000000", "123456", "907314"])
def test_check_code_format_accepts_six_digits(code):
    check_code_format(code)


@pytest.mark.parametrize(
    "code",
    ["", "12345", "1234567", "12 456", "12a456", "123456\n", "١٢٣٤٥٦"],
)
def test_check_code_format_refuses_anything_else(code):
    with pytest.raises(InvalidValidationCode):
        check_code_format(code)
