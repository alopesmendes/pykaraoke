import uuid
from datetime import timedelta

from application.karaoke.commands.guests.delete_finished_guests_command import (
    DeleteFinishedGuestsCommand,
)
from application.karaoke.use_cases.guests.delete_finished_guests_use_case import (
    DeleteFinishedGuestsUseCase,
)
from domain.karaoke.entities.participant_entity import Participant, ParticipantRole
from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from tests.fakes.builders.event_builders import add_big_event
from tests.fakes.builders.playlist_builders import START, add_person

FINISHED = START - timedelta(days=30)
NOW = START + timedelta(hours=4)  # after a 3-hour karaoke starting at START


def add_guest(participants, pseudo: str) -> uuid.UUID:
    guest = Participant(
        id=uuid.uuid4(),
        fullname=pseudo.title(),
        pseudo=pseudo,
        created_at=START,
        role=ParticipantRole.GUEST,
    )
    participants.add_guest(guest)
    return guest.id


def link(participations, event, guest_id):
    participations.add(
        Participation(
            id=uuid.uuid4(),
            event_id=event.id,
            participant_id=guest_id,
            intent=Intent.GOING,
            placement=Placement.ACCEPTED,
            invites=0,
            signed_up_at=START,
        )
    )


def delete_finished(events, participants, participations):
    return DeleteFinishedGuestsUseCase(events, participants, participations).execute(
        DeleteFinishedGuestsCommand(now=NOW)
    )


def test_guest_is_deleted_with_participations_when_latest_event_is_over(
    events, participants, participations
):
    finished = add_big_event(events, starts_at=FINISHED)
    guest_id = add_guest(participants, "sakura")
    link(participations, finished, guest_id)

    removed = delete_finished(events, participants, participations)

    assert removed == 1
    assert participants.find_guest_by_pseudo("sakura") is None
    assert participations.list_for_participant(guest_id) == []


def test_guest_is_kept_when_a_later_event_is_not_over(events, participants, participations):
    finished = add_big_event(events, starts_at=FINISHED)
    upcoming = add_big_event(events, starts_at=START + timedelta(days=7))
    guest_id = add_guest(participants, "sakura")
    link(participations, finished, guest_id)
    link(participations, upcoming, guest_id)

    removed = delete_finished(events, participants, participations)

    assert removed == 0
    assert participants.find_guest_by_pseudo("sakura") is not None
    assert {p.event_id for p in participations.list_for_participant(guest_id)} == {
        finished.id,
        upcoming.id,
    }


def test_users_are_never_deleted_by_the_guest_cleanup(events, participants, participations):
    finished = add_big_event(events, starts_at=FINISHED)
    user_id = add_person(participants, "marie")
    link(participations, finished, user_id)

    assert delete_finished(events, participants, participations) == 0
    assert participants.get_many([user_id])
