import pytest

from application.karaoke.commands.accounts.make_admin_command import MakeAdminCommand
from application.karaoke.commands.accounts.sign_up_command import SignUpCommand
from application.karaoke.use_cases.accounts.make_admin_use_case import MakeAdminUseCase
from application.karaoke.use_cases.accounts.sign_up_use_case import SignUpUseCase
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound
from tests.fakes.builders.account_builders import PASSWORD, SIGNED_UP_AT


def sign_up_marie(participants, hasher, issuer):
    SignUpUseCase(participants, hasher, issuer).execute(
        SignUpCommand(fullname="Marie Curie", pseudo="marie", password=PASSWORD, now=SIGNED_UP_AT)
    )


def test_make_admin_grants_the_role_whatever_the_case_of_the_pseudo(participants, hasher, issuer):
    sign_up_marie(participants, hasher, issuer)

    MakeAdminUseCase(participants).execute(MakeAdminCommand(pseudo="MARIE", now=SIGNED_UP_AT))

    assert participants.admins == {"marie"}


def test_make_admin_also_verifies_the_account(participants, hasher, issuer):
    sign_up_marie(participants, hasher, issuer)

    MakeAdminUseCase(participants).execute(MakeAdminCommand(pseudo="MARIE", now=SIGNED_UP_AT))

    person, _ = participants.find_by_pseudo("marie")
    assert person.verified_at == SIGNED_UP_AT


def test_make_admin_is_refused_when_no_participant_has_the_pseudo(participants):
    with pytest.raises(ParticipantNotFound):
        MakeAdminUseCase(participants).execute(MakeAdminCommand(pseudo="nobody", now=SIGNED_UP_AT))
