import uuid
from datetime import UTC, datetime

import pytest

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.models.verification_code_model import VerificationCodeModel
from domain.karaoke.entities.verification_channel_entity import VerificationChannel

pytestmark = pytest.mark.django_db

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def make_participant(pseudo="marie"):
    return ParticipantModel.objects.create(
        id=uuid.uuid4(),
        fullname="Marie Curie",
        pseudo=pseudo,
        created_at=NOW,
    )


def test_new_participant_is_not_verified():
    assert make_participant().verified_at is None


def test_verification_code_stores_no_contact_column():
    columns = {field.name for field in VerificationCodeModel._meta.concrete_fields}

    assert columns == {"id", "participant", "channel", "code_hash", "sent_at", "failed_tries"}


def test_channel_choices_match_the_domain():
    field = VerificationCodeModel._meta.get_field("channel")

    assert {value for value, _label in field.choices} == {c.value for c in VerificationChannel}


def test_deleting_a_participant_deletes_their_codes():
    person = make_participant()
    VerificationCodeModel.objects.create(
        participant=person, channel="email", code_hash="hash", sent_at=NOW, failed_tries=0
    )

    person.delete()

    assert VerificationCodeModel.objects.count() == 0
