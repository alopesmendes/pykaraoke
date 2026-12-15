import pytest

from application.karaoke.services import sign_in, sign_up
from domain.karaoke.exceptions import InvalidCredentials

PASSWORD = "Karaoke-night-1"


@pytest.fixture
def marie(participants, hasher, issuer):
    return sign_up(
        participants, hasher, issuer, fullname="Marie Curie", pseudo="marie", password=PASSWORD
    )


def test_sign_in_returns_tokens_for_the_right_password(participants, hasher, issuer, bans, marie):
    tokens = sign_in(participants, hasher, issuer, bans, pseudo="marie", password=PASSWORD)

    assert tokens == issuer.issue(marie.participant.id)


def test_sign_in_matches_the_pseudo_case_insensitively(participants, hasher, issuer, bans, marie):
    tokens = sign_in(participants, hasher, issuer, bans, pseudo="MARIE", password=PASSWORD)

    assert tokens == issuer.issue(marie.participant.id)


def test_wrong_password_is_refused(participants, hasher, issuer, bans, marie):
    with pytest.raises(InvalidCredentials):
        sign_in(participants, hasher, issuer, bans, pseudo="marie", password="wrong-password")


def test_unknown_pseudo_and_wrong_password_raise_the_same_error(
    participants, hasher, issuer, bans, marie
):
    with pytest.raises(InvalidCredentials) as wrong_password:
        sign_in(participants, hasher, issuer, bans, pseudo="marie", password="wrong-password")
    with pytest.raises(InvalidCredentials) as unknown_pseudo:
        sign_in(participants, hasher, issuer, bans, pseudo="nobody", password="wrong-password")

    assert str(wrong_password.value) == str(unknown_pseudo.value)


@pytest.mark.parametrize("pseudo", ["marie", "nobody"])
def test_both_paths_run_one_password_hash_computation(
    participants, hasher, issuer, bans, marie, pseudo
):
    hasher.calls.clear()

    with pytest.raises(InvalidCredentials):
        sign_in(participants, hasher, issuer, bans, pseudo=pseudo, password="wrong-password")

    # A known pseudo verifies the hash; an unknown one hashes, so timing does not reveal it.
    assert len(hasher.calls) == 1
