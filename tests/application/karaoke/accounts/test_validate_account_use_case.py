import uuid

import pytest

from application.karaoke.commands.accounts.sign_up_command import SignUpCommand
from application.karaoke.commands.accounts.validate_account_command import ValidateAccountCommand
from application.karaoke.use_cases.accounts.sign_up_use_case import SignUpUseCase
from application.karaoke.use_cases.accounts.validate_account_use_case import ValidateAccountUseCase
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound
from tests.fakes.builders.account_builders import PASSWORD, SIGNED_UP_AT

LATER = SIGNED_UP_AT.replace(hour=15)


def sign_up(participants, hasher, issuer):
    result = SignUpUseCase(participants, hasher, issuer).execute(
        SignUpCommand(fullname="Marie Curie", pseudo="marie", password=PASSWORD, now=SIGNED_UP_AT)
    )
    return result.participant


def test_validate_account_verifies_an_unverified_participant(participants, hasher, issuer):
    person = sign_up(participants, hasher, issuer)
    assert person.verified_at is None

    ValidateAccountUseCase(participants).execute(
        ValidateAccountCommand(participant_id=person.id, now=LATER)
    )

    assert participants.get_many([person.id])[person.id].verified_at == LATER


def test_validate_account_keeps_the_first_date_when_already_verified(participants, hasher, issuer):
    person = sign_up(participants, hasher, issuer)
    use_case = ValidateAccountUseCase(participants)
    use_case.execute(ValidateAccountCommand(participant_id=person.id, now=LATER))

    use_case.execute(ValidateAccountCommand(participant_id=person.id, now=LATER.replace(day=9)))

    assert participants.get_many([person.id])[person.id].verified_at == LATER


def test_validate_account_is_refused_for_an_unknown_participant(participants):
    with pytest.raises(ParticipantNotFound):
        ValidateAccountUseCase(participants).execute(
            ValidateAccountCommand(participant_id=uuid.uuid4(), now=LATER)
        )
