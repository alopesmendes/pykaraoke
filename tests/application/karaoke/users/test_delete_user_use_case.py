import uuid

import pytest

from application.karaoke.commands.users.delete_user_command import DeleteUserCommand
from application.karaoke.use_cases.users.delete_user_use_case import DeleteUserUseCase
from domain.karaoke.exceptions.participant_exceptions import (
    CannotDeleteSelf,
    CannotDeleteStaff,
    UserNotFound,
)
from tests.fakes.builders.user_builders import add_user


@pytest.fixture
def delete_user(participants, issuer):
    return DeleteUserUseCase(participants, issuer).execute


def test_deleting_a_user_removes_them_and_revokes_their_tokens(delete_user, participants, issuer):
    admin = add_user(participants, "admin")
    who = add_user(participants, "marie")

    delete_user(DeleteUserCommand(participant_id=who, caller_id=admin))

    assert participants.get_many([who]) == {}
    assert participants.get_many([admin]) != {}
    assert issuer.revoked == [who]


def test_deleting_the_caller_is_refused_and_keeps_them(delete_user, participants, issuer):
    admin = add_user(participants, "admin")
    participants.grant_staff("admin")

    with pytest.raises(CannotDeleteSelf):
        delete_user(DeleteUserCommand(participant_id=admin, caller_id=admin))

    assert participants.get_many([admin]) != {}
    assert issuer.revoked == []


def test_deleting_another_admin_is_refused_and_keeps_them(delete_user, participants, issuer):
    admin, other = add_user(participants, "admin"), add_user(participants, "other")
    participants.grant_staff("other")

    with pytest.raises(CannotDeleteStaff):
        delete_user(DeleteUserCommand(participant_id=other, caller_id=admin))

    assert participants.get_many([other]) != {}
    assert issuer.revoked == []


def test_deleting_an_unknown_user_is_refused(delete_user, participants):
    admin = add_user(participants, "admin")

    with pytest.raises(UserNotFound):
        delete_user(DeleteUserCommand(participant_id=uuid.uuid4(), caller_id=admin))
