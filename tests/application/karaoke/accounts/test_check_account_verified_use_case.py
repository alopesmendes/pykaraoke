import uuid
from datetime import UTC, datetime

import pytest

from application.karaoke.queries.accounts.check_account_verified_query import (
    CheckAccountVerifiedQuery,
)
from application.karaoke.use_cases.accounts.check_account_verified_use_case import (
    CheckAccountVerifiedUseCase,
)
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


def check(participants, participant_id):
    return CheckAccountVerifiedUseCase(participants).execute(
        CheckAccountVerifiedQuery(participant_id=participant_id)
    )


def test_a_new_account_is_not_verified_until_it_is_marked(participants):
    person = Participant(id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=NOW)
    participants.add_with_password(person, "hash")
    assert check(participants, person.id) is False

    participants.mark_verified(person.id, NOW)

    assert check(participants, person.id) is True


def test_an_unknown_participant_is_refused(participants):
    with pytest.raises(ParticipantNotFound):
        check(participants, uuid.uuid4())
