import uuid

import pytest

from application.karaoke.commands.accounts.sign_in_command import SignInCommand
from application.karaoke.commands.accounts.sign_up_command import SignUpCommand
from application.karaoke.commands.events.ban_participant_command import BanParticipantCommand
from application.karaoke.use_cases.accounts.sign_in_use_case import SignInUseCase
from application.karaoke.use_cases.accounts.sign_up_use_case import SignUpUseCase
from application.karaoke.use_cases.events.ban_participant_use_case import BanParticipantUseCase
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.exceptions.participant_exceptions import InvalidCredentials
from tests.fakes.builders.account_builders import PASSWORD, SIGNED_UP_AT
from tests.fakes.builders.playlist_builders import BEFORE_DEADLINE
from tests.fakes.security.fake_token_issuer import FakeTokenIssuer


@pytest.fixture
def marie(participants, hasher, issuer):
    return SignUpUseCase(participants, hasher, issuer).execute(
        SignUpCommand(fullname="Marie Curie", pseudo="marie", password=PASSWORD, now=SIGNED_UP_AT)
    )


def test_global_ban_turns_a_correct_password_into_invalid_credentials(
    participants, hasher, issuer, bans, events, participations, songs, duets
):
    created = SignUpUseCase(participants, hasher, issuer).execute(
        SignUpCommand(fullname="Marie Curie", pseudo="marie", password=PASSWORD, now=SIGNED_UP_AT)
    )
    BanParticipantUseCase(
        events, participations, bans, FakeTokenIssuer(), songs, duets, participants
    ).execute(
        BanParticipantCommand(
            participant_id=created.participant.id, event_id=None, now=BEFORE_DEADLINE
        )
    )

    with pytest.raises(InvalidCredentials):
        SignInUseCase(participants, hasher, issuer, bans).execute(
            SignInCommand(pseudo="marie", password=PASSWORD)
        )


def test_sign_in_returns_tokens_for_the_right_password(participants, hasher, issuer, bans, marie):
    tokens = SignInUseCase(participants, hasher, issuer, bans).execute(
        SignInCommand(pseudo="marie", password=PASSWORD)
    )

    assert tokens == issuer.issue(marie.participant.id)


def test_sign_in_matches_the_pseudo_case_insensitively(participants, hasher, issuer, bans, marie):
    tokens = SignInUseCase(participants, hasher, issuer, bans).execute(
        SignInCommand(pseudo="MARIE", password=PASSWORD)
    )

    assert tokens == issuer.issue(marie.participant.id)


@pytest.mark.usefixtures("marie")
def test_wrong_password_is_refused(participants, hasher, issuer, bans):
    with pytest.raises(InvalidCredentials):
        SignInUseCase(participants, hasher, issuer, bans).execute(
            SignInCommand(pseudo="marie", password="wrong-password")
        )


@pytest.mark.usefixtures("marie")
def test_unknown_pseudo_and_wrong_password_raise_the_same_error(participants, hasher, issuer, bans):
    with pytest.raises(InvalidCredentials) as wrong_password:
        SignInUseCase(participants, hasher, issuer, bans).execute(
            SignInCommand(pseudo="marie", password="wrong-password")
        )
    with pytest.raises(InvalidCredentials) as unknown_pseudo:
        SignInUseCase(participants, hasher, issuer, bans).execute(
            SignInCommand(pseudo="nobody", password="wrong-password")
        )

    assert str(wrong_password.value) == str(unknown_pseudo.value)


@pytest.mark.parametrize("pseudo", ["marie", "nobody"])
@pytest.mark.usefixtures("marie")
def test_both_paths_run_one_password_hash_computation(participants, hasher, issuer, bans, pseudo):
    hasher.calls.clear()

    with pytest.raises(InvalidCredentials):
        SignInUseCase(participants, hasher, issuer, bans).execute(
            SignInCommand(pseudo=pseudo, password="wrong-password")
        )

    # A known pseudo verifies the hash; an unknown one hashes, so timing does not reveal it.
    assert len(hasher.calls) == 1


def test_a_password_longer_than_the_sign_up_maximum_still_signs_in(
    participants, hasher, issuer, bans
):
    long_password = "Ab1!" * 10  # 40 characters, stored before the 24 limit
    created = Participant(
        id=uuid.uuid4(), fullname="Paul Old", pseudo="paul", created_at=SIGNED_UP_AT
    )
    participants.add_with_password(created, hasher.hash(long_password))

    tokens = SignInUseCase(participants, hasher, issuer, bans).execute(
        SignInCommand(pseudo="paul", password=long_password)
    )

    assert tokens == issuer.issue(created.id)
