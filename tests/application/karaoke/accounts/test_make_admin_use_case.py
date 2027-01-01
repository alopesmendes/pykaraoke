import uuid
from dataclasses import replace

import pytest

from application.karaoke.commands.accounts.make_admin_command import MakeAdminCommand
from application.karaoke.commands.accounts.sign_up_command import SignUpCommand
from application.karaoke.use_cases.accounts.make_admin_use_case import MakeAdminUseCase
from application.karaoke.use_cases.accounts.sign_up_use_case import SignUpUseCase
from domain.karaoke.entities.participant_entity import Participant, ParticipantRole
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound
from tests.fakes.builders.account_builders import PASSWORD, SIGNED_UP_AT


def sign_up_marie(participants, hasher, issuer):
    SignUpUseCase(participants, hasher, issuer).execute(
        SignUpCommand(fullname="Marie Curie", pseudo="marie", password=PASSWORD, now=SIGNED_UP_AT)
    )


def test_make_admin_grants_the_role_whatever_the_case_of_the_pseudo(participants, hasher, issuer):
    sign_up_marie(participants, hasher, issuer)

    MakeAdminUseCase(participants, issuer).execute(
        MakeAdminCommand(pseudo="MARIE", now=SIGNED_UP_AT)
    )

    assert participants.admins == {"marie"}


def test_make_admin_also_verifies_the_account(participants, hasher, issuer):
    sign_up_marie(participants, hasher, issuer)

    MakeAdminUseCase(participants, issuer).execute(
        MakeAdminCommand(pseudo="MARIE", now=SIGNED_UP_AT)
    )

    person, _ = participants.find_by_pseudo("marie")
    assert person.verified_at == SIGNED_UP_AT


def test_make_admin_is_refused_when_no_participant_has_the_pseudo(participants, issuer):
    with pytest.raises(ParticipantNotFound):
        MakeAdminUseCase(participants, issuer).execute(
            MakeAdminCommand(pseudo="nobody", now=SIGNED_UP_AT)
        )


def test_make_admin_ends_the_tokens_the_participant_already_holds(participants, hasher, issuer):
    sign_up_marie(participants, hasher, issuer)
    person, _ = participants.find_by_pseudo("marie")

    MakeAdminUseCase(participants, issuer).execute(
        MakeAdminCommand(pseudo="MARIE", now=SIGNED_UP_AT)
    )

    assert issuer.revoked == [person.id]
    assert participants.token_versions[person.id] == 1


def test_make_admin_on_an_admin_changes_nothing_about_their_tokens(participants, hasher, issuer):
    sign_up_marie(participants, hasher, issuer)
    command = MakeAdminCommand(pseudo="marie", now=SIGNED_UP_AT)
    MakeAdminUseCase(participants, issuer).execute(command)

    MakeAdminUseCase(participants, issuer).execute(command)

    person, _ = participants.find_by_pseudo("marie")
    assert issuer.revoked == [person.id]
    assert participants.token_versions[person.id] == 1


def test_make_admin_is_refused_for_a_guest(participants, hasher, issuer):
    sign_up_marie(participants, hasher, issuer)
    person, password_hash = participants.find_by_pseudo("marie")
    participants.participants["marie"] = replace(person, role=ParticipantRole.GUEST)

    with pytest.raises(ParticipantNotFound):
        MakeAdminUseCase(participants, issuer).execute(
            MakeAdminCommand(pseudo="marie", now=SIGNED_UP_AT)
        )

    assert participants.admins == set()


def test_make_admin_never_targets_a_guest(participants, issuer):
    participants.add_guest(
        Participant(
            id=uuid.uuid4(),
            fullname="Sakura Tanaka",
            pseudo="sakura",
            created_at=SIGNED_UP_AT,
            role=ParticipantRole.GUEST,
        )
    )

    with pytest.raises(ParticipantNotFound):
        MakeAdminUseCase(participants, issuer).execute(
            MakeAdminCommand(pseudo="sakura", now=SIGNED_UP_AT)
        )

    assert participants.admins == set()
    assert participants.find_guest_by_pseudo("sakura").role is ParticipantRole.GUEST
