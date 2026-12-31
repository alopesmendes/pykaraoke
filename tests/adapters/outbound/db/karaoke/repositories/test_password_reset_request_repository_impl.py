import uuid
from datetime import UTC, datetime

import pytest

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.models.password_reset_request_model import (
    PasswordResetRequestModel,
)
from adapters.outbound.db.karaoke.repositories.password_reset_request_repository_impl import (
    PasswordResetRequestRepositoryImpl,
)
from domain.karaoke.entities.password_reset_request_entity import PasswordResetRequest

pytestmark = pytest.mark.django_db

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def add_person(pseudo="marie"):
    return ParticipantModel.objects.create(
        id=uuid.uuid4(), fullname=pseudo.title(), pseudo=pseudo, created_at=NOW
    )


def request_for(person, *, email="marie@example.com", language="fr", created_at=NOW):
    return PasswordResetRequest(
        participant_id=person.id,
        pseudo=person.pseudo,
        email=email,
        language=language,
        created_at=created_at,
    )


def test_a_pending_request_is_stored_with_its_pseudo_email_and_language():
    person = add_person()

    PasswordResetRequestRepositoryImpl().replace_pending(request_for(person, language="ja"))

    row = PasswordResetRequestModel.objects.get(participant=person)
    assert row.pseudo == "marie"
    assert row.email == "marie@example.com"
    assert row.language == "ja"
    assert row.created_at == NOW


def test_a_second_request_replaces_the_pending_one_of_the_same_account():
    person = add_person()
    repo = PasswordResetRequestRepositoryImpl()
    repo.replace_pending(request_for(person, email="first@example.com"))

    repo.replace_pending(request_for(person, email="second@example.com"))

    assert PasswordResetRequestModel.objects.count() == 1
    assert PasswordResetRequestModel.objects.get().email == "second@example.com"


def test_requests_of_two_accounts_do_not_replace_each_other():
    repo = PasswordResetRequestRepositoryImpl()
    marie, paul = add_person("marie"), add_person("paul")

    repo.replace_pending(request_for(marie))
    repo.replace_pending(request_for(paul, email="paul@example.com"))

    assert PasswordResetRequestModel.objects.count() == 2


def test_pending_requests_are_listed_oldest_first_as_entities():
    repo = PasswordResetRequestRepositoryImpl()
    marie, paul = add_person("marie"), add_person("paul")
    later = datetime(2027, 1, 1, 12, 5, tzinfo=UTC)
    repo.replace_pending(request_for(paul, email="paul@example.com", created_at=later))
    repo.replace_pending(request_for(marie, language="ja"))

    listed = repo.list_pending()

    assert [entity.pseudo for entity in listed] == ["marie", "paul"]
    assert listed[0] == request_for(marie, language="ja")


def test_nothing_is_listed_when_no_request_is_pending():
    assert PasswordResetRequestRepositoryImpl().list_pending() == []


def test_get_pending_returns_the_account_request_as_an_entity():
    person = add_person()
    repo = PasswordResetRequestRepositoryImpl()
    repo.replace_pending(request_for(person, language="ja"))

    assert repo.get_pending(person.id) == request_for(person, language="ja")


def test_get_pending_is_none_for_an_account_with_no_request():
    assert PasswordResetRequestRepositoryImpl().get_pending(uuid.uuid4()) is None


def test_delete_removes_only_that_accounts_request():
    repo = PasswordResetRequestRepositoryImpl()
    marie, paul = add_person("marie"), add_person("paul")
    repo.replace_pending(request_for(marie))
    repo.replace_pending(request_for(paul, email="paul@example.com"))

    repo.delete(marie.id)

    assert repo.get_pending(marie.id) is None
    assert repo.get_pending(paul.id) is not None


def test_delete_of_an_account_with_no_request_does_nothing():
    PasswordResetRequestRepositoryImpl().delete(uuid.uuid4())
