import uuid

import pytest

from application.karaoke.queries.events.get_profile_query import GetProfileQuery
from application.karaoke.use_cases.events.get_profile_use_case import GetProfileUseCase
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound
from tests.fakes.builders.playlist_builders import START


def test_profile_gives_the_name_and_the_staff_flag_the_caller_passed(participants):
    marie = Participant(id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=START)
    participants.add_with_password(marie, "hash")

    profile = GetProfileUseCase(participants).execute(
        GetProfileQuery(participant_id=marie.id, is_staff=True)
    )

    assert (profile.pseudo, profile.fullname, profile.is_staff) == ("marie", "Marie Curie", True)


def test_profile_of_a_vanished_participant_is_refused(participants):
    with pytest.raises(ParticipantNotFound):
        GetProfileUseCase(participants).execute(
            GetProfileQuery(participant_id=uuid.uuid4(), is_staff=False)
        )


def test_profile_says_whether_the_account_is_verified(participants):
    marie = Participant(id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=START)
    participants.add_with_password(marie, "hash")
    ask = GetProfileUseCase(participants).execute
    query = GetProfileQuery(participant_id=marie.id, is_staff=False)
    assert ask(query).is_verified is False

    participants.mark_verified(marie.id, START)

    assert ask(query).is_verified is True
