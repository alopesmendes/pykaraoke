import uuid

from application.karaoke.commands.accounts.sign_up_command import SignUpCommand
from application.karaoke.queries.accounts.check_token_is_current_query import (
    CheckTokenIsCurrentQuery,
)
from application.karaoke.use_cases.accounts.check_token_is_current_use_case import (
    CheckTokenIsCurrentUseCase,
)
from application.karaoke.use_cases.accounts.sign_up_use_case import SignUpUseCase
from tests.fakes.builders.account_builders import PASSWORD, SIGNED_UP_AT


def sign_up_marie(participants, hasher, issuer) -> uuid.UUID:
    result = SignUpUseCase(participants, hasher, issuer).execute(
        SignUpCommand(fullname="Marie Curie", pseudo="marie", password=PASSWORD, now=SIGNED_UP_AT)
    )
    return result.participant.id


def test_a_token_with_the_stored_role_and_version_is_current(participants, hasher, issuer):
    who = sign_up_marie(participants, hasher, issuer)

    current = CheckTokenIsCurrentUseCase(participants).execute(
        CheckTokenIsCurrentQuery(participant_id=who, role="participant", token_version=0)
    )

    assert current is True


def test_a_token_from_before_a_version_bump_is_not_current(participants, hasher, issuer):
    who = sign_up_marie(participants, hasher, issuer)
    participants.bump_token_version(who)

    current = CheckTokenIsCurrentUseCase(participants).execute(
        CheckTokenIsCurrentQuery(participant_id=who, role="participant", token_version=0)
    )

    assert current is False


def test_a_token_with_a_stale_role_is_not_current(participants, hasher, issuer):
    who = sign_up_marie(participants, hasher, issuer)
    participants.grant_staff("marie")

    current = CheckTokenIsCurrentUseCase(participants).execute(
        CheckTokenIsCurrentQuery(participant_id=who, role="participant", token_version=0)
    )

    assert current is False


def test_a_token_without_claims_is_not_current(participants, hasher, issuer):
    who = sign_up_marie(participants, hasher, issuer)

    current = CheckTokenIsCurrentUseCase(participants).execute(
        CheckTokenIsCurrentQuery(participant_id=who, role=None, token_version=None)
    )

    assert current is False


def test_a_token_for_an_unknown_participant_is_not_current(participants):
    current = CheckTokenIsCurrentUseCase(participants).execute(
        CheckTokenIsCurrentQuery(participant_id=uuid.uuid4(), role="participant", token_version=0)
    )

    assert current is False
