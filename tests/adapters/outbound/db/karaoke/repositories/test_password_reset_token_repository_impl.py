import uuid
from datetime import UTC, datetime

import pytest

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.models.password_reset_token_model import (
    PasswordResetTokenModel,
)
from adapters.outbound.db.karaoke.repositories.password_reset_token_repository_impl import (
    PasswordResetTokenRepositoryImpl,
)
from domain.karaoke.entities.password_reset_token_entity import PasswordResetToken

pytestmark = pytest.mark.django_db

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def add_person(pseudo="marie"):
    return ParticipantModel.objects.create(
        id=uuid.uuid4(), fullname=pseudo.title(), pseudo=pseudo, created_at=NOW
    )


def link_for(person, token_hash="a" * 64):
    return PasswordResetToken(participant_id=person.id, token_hash=token_hash, created_at=NOW)


def test_a_new_link_is_stored_as_its_hash_and_dates_only():
    person = add_person()

    PasswordResetTokenRepositoryImpl().replace_for_participant(link_for(person, "b" * 64))

    row = PasswordResetTokenModel.objects.get(participant=person)
    assert row.token_hash == "b" * 64
    assert row.created_at == NOW
    assert row.used_at is None


def test_a_new_link_replaces_the_earlier_links_of_the_same_account():
    person = add_person()
    repo = PasswordResetTokenRepositoryImpl()
    repo.replace_for_participant(link_for(person, "b" * 64))

    repo.replace_for_participant(link_for(person, "c" * 64))

    assert list(PasswordResetTokenModel.objects.values_list("token_hash", flat=True)) == ["c" * 64]


def test_links_of_other_accounts_are_kept():
    marie, paul = add_person("marie"), add_person("paul")
    repo = PasswordResetTokenRepositoryImpl()
    repo.replace_for_participant(link_for(paul, "d" * 64))

    repo.replace_for_participant(link_for(marie, "e" * 64))

    assert PasswordResetTokenModel.objects.filter(participant=paul).count() == 1
    assert PasswordResetTokenModel.objects.filter(participant=marie).count() == 1


def test_get_by_hash_returns_the_link_as_an_entity():
    person = add_person()
    repo = PasswordResetTokenRepositoryImpl()
    repo.replace_for_participant(link_for(person, "f" * 64))

    found = repo.get_by_hash("f" * 64)

    assert found == link_for(person, "f" * 64)


def test_get_by_hash_is_none_for_an_unknown_hash():
    assert PasswordResetTokenRepositoryImpl().get_by_hash("0" * 64) is None


def test_delete_for_participant_removes_that_accounts_links_only():
    marie, paul = add_person("marie"), add_person("paul")
    repo = PasswordResetTokenRepositoryImpl()
    repo.replace_for_participant(link_for(marie, "1" * 64))
    repo.replace_for_participant(link_for(paul, "2" * 64))

    repo.delete_for_participant(marie.id)

    assert repo.get_by_hash("1" * 64) is None
    assert repo.get_by_hash("2" * 64) is not None
