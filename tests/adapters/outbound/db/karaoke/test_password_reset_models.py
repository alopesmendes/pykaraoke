import uuid
from datetime import UTC, datetime

import pytest
from django.db import IntegrityError, transaction

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.models.password_reset_request_model import (
    PasswordResetRequestModel,
)
from adapters.outbound.db.karaoke.models.password_reset_token_model import (
    PasswordResetTokenModel,
)

pytestmark = pytest.mark.django_db

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def make_participant(pseudo="marie"):
    return ParticipantModel.objects.create(
        id=uuid.uuid4(),
        fullname="Marie Curie",
        pseudo=pseudo,
        created_at=NOW,
    )


def column_names(model):
    return {field.name for field in model._meta.concrete_fields}


def test_request_table_holds_the_typed_email_and_nothing_else_personal():
    assert column_names(PasswordResetRequestModel) == {
        "id",
        "participant",
        "pseudo",
        "email",
        "language",
        "created_at",
    }


def test_token_table_holds_only_its_hash_and_dates():
    assert column_names(PasswordResetTokenModel) == {
        "id",
        "participant",
        "token_hash",
        "created_at",
        "used_at",
    }


def test_participant_keeps_the_reset_counter_and_nothing_else_new():
    columns = column_names(ParticipantModel)

    assert {"reset_last_requested_at", "reset_window_started_at", "reset_window_count"} <= columns
    assert "contact_hash" not in columns


def test_new_participant_has_an_empty_reset_counter():
    person = make_participant()

    person.refresh_from_db()

    assert person.reset_last_requested_at is None
    assert person.reset_window_started_at is None
    assert person.reset_window_count == 0


def test_an_account_has_at_most_one_pending_request():
    person = make_participant()
    PasswordResetRequestModel.objects.create(
        participant=person, pseudo="marie", email="marie@example.com", created_at=NOW
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        PasswordResetRequestModel.objects.create(
            participant=person, pseudo="marie", email="other@example.com", created_at=NOW
        )


def test_a_token_hash_is_stored_once():
    person = make_participant()
    PasswordResetTokenModel.objects.create(participant=person, token_hash="abc", created_at=NOW)

    with pytest.raises(IntegrityError), transaction.atomic():
        PasswordResetTokenModel.objects.create(participant=person, token_hash="abc", created_at=NOW)


def test_deleting_a_participant_deletes_their_request_and_tokens():
    person = make_participant()
    PasswordResetRequestModel.objects.create(
        participant=person, pseudo="marie", email="marie@example.com", created_at=NOW
    )
    PasswordResetTokenModel.objects.create(participant=person, token_hash="abc", created_at=NOW)

    person.delete()

    assert PasswordResetRequestModel.objects.count() == 0
    assert PasswordResetTokenModel.objects.count() == 0
