import uuid
from datetime import datetime

import pytest

from domain.karaoke.entities.participant_entity import (
    FULLNAME_MAX_LENGTH,
    PSEUDO_MAX_LENGTH,
    Participant,
)
from domain.karaoke.exceptions.participant_exceptions import InvalidParticipantData
from domain.karaoke.rules.account_rules import (
    PASSWORD_MAX_LENGTH,
    PASSWORD_MIN_LENGTH,
    check_password_length,
    check_password_strength,
)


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
