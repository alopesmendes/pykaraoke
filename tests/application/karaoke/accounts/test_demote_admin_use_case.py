import pytest

from application.karaoke.commands.accounts.demote_admin_command import DemoteAdminCommand
from application.karaoke.commands.accounts.make_admin_command import MakeAdminCommand
from application.karaoke.commands.accounts.sign_up_command import SignUpCommand
from application.karaoke.use_cases.accounts.demote_admin_use_case import DemoteAdminUseCase
from application.karaoke.use_cases.accounts.make_admin_use_case import MakeAdminUseCase
from application.karaoke.use_cases.accounts.sign_up_use_case import SignUpUseCase
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound
from tests.fakes.builders.account_builders import PASSWORD, SIGNED_UP_AT


def admin_marie(participants, hasher, issuer):
    SignUpUseCase(participants, hasher, issuer).execute(
        SignUpCommand(fullname="Marie Curie", pseudo="marie", password=PASSWORD, now=SIGNED_UP_AT)
    )
    MakeAdminUseCase(participants, issuer).execute(
        MakeAdminCommand(pseudo="marie", now=SIGNED_UP_AT)
    )
    person, _ = participants.find_by_pseudo("marie")
    issuer.revoked.clear()
    return person


def test_demote_admin_takes_the_role_away_whatever_the_case_of_the_pseudo(
    participants, hasher, issuer
):
    admin_marie(participants, hasher, issuer)

    DemoteAdminUseCase(participants, issuer).execute(DemoteAdminCommand(pseudo="MARIE"))

    assert participants.admins == set()


def test_demote_admin_ends_the_tokens_the_participant_holds(participants, hasher, issuer):
    person = admin_marie(participants, hasher, issuer)
    version_before = participants.token_versions[person.id]

    DemoteAdminUseCase(participants, issuer).execute(DemoteAdminCommand(pseudo="marie"))

    assert issuer.revoked == [person.id]
    assert participants.token_versions[person.id] == version_before + 1


def test_demote_admin_on_a_non_admin_changes_nothing(participants, hasher, issuer):
    person = admin_marie(participants, hasher, issuer)
    DemoteAdminUseCase(participants, issuer).execute(DemoteAdminCommand(pseudo="marie"))
    version_after_first = participants.token_versions[person.id]

    DemoteAdminUseCase(participants, issuer).execute(DemoteAdminCommand(pseudo="marie"))

    assert participants.token_versions[person.id] == version_after_first
    assert issuer.revoked == [person.id]


def test_demote_admin_is_refused_when_no_participant_has_the_pseudo(participants, issuer):
    with pytest.raises(ParticipantNotFound):
        DemoteAdminUseCase(participants, issuer).execute(DemoteAdminCommand(pseudo="nobody"))
