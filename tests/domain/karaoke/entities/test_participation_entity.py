import uuid
from datetime import UTC, datetime

import pytest

from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.exceptions.participation_exceptions import InvalidInvites


def test_participation_is_rejected_when_invites_are_negative():
    with pytest.raises(InvalidInvites):
        Participation(
            id=uuid.uuid4(),
            event_id=uuid.uuid4(),
            participant_id=uuid.uuid4(),
            intent=Intent.GOING,
            placement=Placement.WAITING,
            invites=-1,
            signed_up_at=datetime(2027, 1, 1, tzinfo=UTC),
        )
