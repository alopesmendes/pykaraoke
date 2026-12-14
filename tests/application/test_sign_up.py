import pytest

from application.karaoke.services import sign_up
from domain.karaoke.entities import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH
from domain.karaoke.exceptions import InvalidParticipantData, PseudoTaken

PASSWORD = "Karaoke-night-1"


def test_sign_up_stores_the_hash_not_the_password(participants, hasher, issuer):
    sign_up(participants, hasher, issuer, fullname="Marie Curie", pseudo="marie", password=PASSWORD)

    assert participants.hashes["marie"] == f"hashed:{PASSWORD}"
    assert participants.hashes["marie"] != PASSWORD


@pytest.mark.parametrize(
    "password", ["karaoke-night-1", "KARAOKE-NIGHT-1", "Karaoke-night", "Karaoke1nights"]
)
def test_sign_up_rejects_a_password_missing_a_character_kind(
    participants, hasher, issuer, password
):
    with pytest.raises(InvalidParticipantData):
        sign_up(
            participants, hasher, issuer, fullname="Marie Curie", pseudo="marie", password=password
        )

    assert participants.participants == {}


def test_sign_up_returns_tokens_for_the_new_participant(participants, hasher, issuer):
    result = sign_up(
        participants, hasher, issuer, fullname="Marie Curie", pseudo="marie", password=PASSWORD
    )

    assert result.tokens == issuer.issue(result.participant.id)


def test_sign_up_rejects_a_pseudo_differing_only_by_case(participants, hasher, issuer):
    sign_up(participants, hasher, issuer, fullname="Marie Curie", pseudo="Marie", password=PASSWORD)

    with pytest.raises(PseudoTaken):
        sign_up(participants, hasher, issuer, fullname="Other", pseudo="marie", password=PASSWORD)


@pytest.mark.parametrize(
    "password", ["a" * (PASSWORD_MIN_LENGTH - 1), "a" * (PASSWORD_MAX_LENGTH + 1)]
)
def test_sign_up_rejects_a_password_outside_the_limits(participants, hasher, issuer, password):
    with pytest.raises(InvalidParticipantData):
        sign_up(
            participants, hasher, issuer, fullname="Marie Curie", pseudo="marie", password=password
        )

    assert participants.participants == {}
