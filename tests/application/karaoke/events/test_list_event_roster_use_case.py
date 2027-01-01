import uuid

from application.karaoke.queries.events.list_event_roster_query import ListEventRosterQuery
from application.karaoke.use_cases.events.list_event_roster_use_case import ListEventRosterUseCase
from domain.karaoke.entities.participant_entity import Participant, ParticipantRole
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import AFTER_DEADLINE, BEFORE_DEADLINE, START


def test_roster_lists_each_participant_with_invites_and_headcount(
    events, participations, bans, participants
):
    event = add_big_event(events, capacity=5)
    marie = Participant(id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=START)
    participants.participants["marie"] = marie
    join_event(events, participations, bans, event, invites=2, now=AFTER_DEADLINE, who=marie.id)

    roster = ListEventRosterUseCase(events, participations, participants).execute(
        ListEventRosterQuery(event_id=event.id)
    )

    assert roster.capacity == 5
    assert roster.seats_taken == 3
    assert [(r.pseudo, r.fullname, r.invites) for r in roster.rows] == [("marie", "Marie Curie", 2)]


def test_roster_of_a_closed_event_is_still_available_to_the_admin(
    events, participations, bans, participants
):
    event = add_big_event(events)
    someone = Participant(id=uuid.uuid4(), fullname="Ana", pseudo="ana", created_at=START)
    participants.participants["ana"] = someone
    join_event(events, participations, bans, event, now=BEFORE_DEADLINE, who=someone.id)

    roster = ListEventRosterUseCase(events, participations, participants).execute(
        ListEventRosterQuery(event_id=event.id)
    )

    assert len(roster.rows) == 1


def test_a_roster_row_carries_the_role_of_the_participant(
    events, participations, bans, participants
):
    event = add_big_event(events)
    ayu = Participant(
        id=uuid.uuid4(),
        fullname="Ailton",
        pseudo="Ayu",
        created_at=START,
        role=ParticipantRole.GUEST,
    )
    participants.participants["Ayu"] = ayu
    join_event(events, participations, bans, event, invites=1, now=AFTER_DEADLINE, who=ayu.id)

    roster = ListEventRosterUseCase(events, participations, participants).execute(
        ListEventRosterQuery(event_id=event.id)
    )

    assert [(r.pseudo, r.role) for r in roster.rows] == [("Ayu", ParticipantRole.GUEST)]
