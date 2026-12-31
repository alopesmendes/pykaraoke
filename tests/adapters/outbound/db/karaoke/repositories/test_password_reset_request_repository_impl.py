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
