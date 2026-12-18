import uuid
from datetime import UTC, datetime

import pytest
from django.db import IntegrityError, transaction

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel

pytestmark = pytest.mark.django_db


def make_participant(pseudo):
    return ParticipantModel.objects.create(
        id=uuid.uuid4(), fullname="Marie Curie", pseudo=pseudo, created_at=datetime.now(UTC)
    )


def test_pseudo_differing_only_by_case_violates_the_constraint():
    make_participant("Marie")

    with pytest.raises(IntegrityError), transaction.atomic():
        make_participant("marie")
