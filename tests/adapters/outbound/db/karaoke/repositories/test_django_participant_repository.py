import uuid
from datetime import UTC, datetime

import pytest
from django.contrib.auth import get_user_model

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.repositories.django_participant_repository import (
    DjangoParticipantRepository,
)
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.exceptions.participant_exceptions import PseudoTaken

pytestmark = pytest.mark.django_db


def make_participant(pseudo):
    return Participant(
        id=uuid.uuid4(), fullname="Marie Curie", pseudo=pseudo, created_at=datetime.now(UTC)
    )


def test_add_then_find_ignores_the_case_of_the_pseudo():
    repo = DjangoParticipantRepository()
    participant = make_participant("Marie")
    repo.add_with_password(participant, "a" * 64)

    assert repo.find_by_pseudo("marie") == (participant, "a" * 64)


def test_find_returns_none_for_an_unknown_pseudo():
    assert DjangoParticipantRepository().find_by_pseudo("marie") is None


def test_duplicate_pseudo_raises_pseudo_taken_and_saves_nothing():
    repo = DjangoParticipantRepository()
    repo.add_with_password(make_participant("Marie"), "a" * 64)

    with pytest.raises(PseudoTaken):
        repo.add_with_password(make_participant("marie"), "b" * 64)

    assert ParticipantModel.objects.count() == 1
    assert get_user_model().objects.count() == 1


def test_add_creates_an_auth_user_named_after_the_participant_id_with_the_hash():
    participant = make_participant("marie")

    DjangoParticipantRepository().add_with_password(participant, "a" * 64)

    user = get_user_model().objects.get(username=str(participant.id))
    assert user.password == "a" * 64
