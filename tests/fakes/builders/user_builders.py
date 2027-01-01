"""Shared setup for the admin user list tests."""

import uuid
from datetime import timedelta

from domain.karaoke.entities.ban_entity import Ban
from domain.karaoke.entities.participant_entity import Participant, ParticipantRole
from tests.fakes.builders.playlist_builders import START


def add_user(
    participants,
    pseudo: str,
    *,
    fullname: str | None = None,
    age_days: int = 0,
    role: ParticipantRole = ParticipantRole.PARTICIPANT,
):
    """A participant created `age_days` before START. Older users come later in the list."""
    person = Participant(
        id=uuid.uuid4(),
        fullname=fullname or pseudo.title(),
        pseudo=pseudo,
        created_at=START - timedelta(days=age_days),
        role=role,
    )
    participants.add_with_password(person, "hash")
    return person.id


def ban(bans, who, event=None):
    bans.add(
        Ban(participant_id=who, event_id=None if event is None else event.id, created_at=START)
    )
