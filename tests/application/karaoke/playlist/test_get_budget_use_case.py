import pytest

from application.karaoke.commands.playlist.answer_duet_command import AnswerDuetCommand
from application.karaoke.commands.playlist.request_duet_command import RequestDuetCommand
from application.karaoke.queries.playlist.get_budget_query import GetBudgetQuery
from application.karaoke.use_cases.playlist.answer_duet_use_case import AnswerDuetUseCase
from application.karaoke.use_cases.playlist.get_budget_use_case import GetBudgetUseCase
from application.karaoke.use_cases.playlist.request_duet_use_case import RequestDuetUseCase
from domain.karaoke.entities.duet_request_entity import DuetStatus
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.exceptions.participation_exceptions import ParticipationNotFound
from tests.fakes.builders.playlist_builders import (
    AFTER_DEADLINE,
    BEFORE_DEADLINE,
    OTHER_YOUTUBE_URL,
    add,
    add_event,
    add_person,
    seat,
    singer,
)


def test_budget_shows_the_share_and_what_is_left(
    events, participations, bans, songs, metadata, participants
):
    # 180 minutes, 3 singers before the deadline: 3600 seconds each.
    event = add_event(events, capacity=3, duration_minutes=180)
    marie = singer(participations, event, participants, "marie")
    add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        OTHER_YOUTUBE_URL,
        duration_seconds=600,
    )

    budget = GetBudgetUseCase(events, participations, songs).execute(
        GetBudgetQuery(event_id=event.id, participant_id=marie, now=BEFORE_DEADLINE)
    )

    assert budget.event_seconds == 180 * 60
    assert budget.singers == 3
    assert budget.share_seconds == 3600
    assert budget.used_seconds == 600
    assert budget.remaining_share_seconds == 3000
    assert budget.event_remaining_seconds == 180 * 60 - 600
    assert budget.approx_songs == 3600 // 210


def test_budget_after_the_deadline_uses_the_accepted_going_count(
    events, participations, songs, participants
):
    event = add_event(events, capacity=6, duration_minutes=120)
    marie = singer(participations, event, participants, "marie")
    singer(participations, event, participants, "ana")
    seat(participations, event, add_person(participants, "bob"), placement=Placement.WAITING)

    budget = GetBudgetUseCase(events, participations, songs).execute(
        GetBudgetQuery(event_id=event.id, participant_id=marie, now=AFTER_DEADLINE)
    )

    assert budget.singers == 2
    assert budget.share_seconds == 120 * 60 // 2


def test_budget_is_not_visible_to_a_not_going_person(
    events, participations, songs, participants, event
):
    not_going = seat(
        participations, event, add_person(participants, "ana"), intent=Intent.NOT_GOING
    )
    with pytest.raises(ParticipationNotFound):
        GetBudgetUseCase(events, participations, songs).execute(
            GetBudgetQuery(event_id=event.id, participant_id=not_going, now=BEFORE_DEADLINE)
        )


def test_duet_accepted_by_the_owner_adds_no_time_to_the_co_singer(
    events, participations, bans, songs, metadata, duets, participants
):
    event = add_event(events, capacity=3, duration_minutes=180)
    marie = singer(participations, event, participants, "marie")
    ana = singer(participations, event, participants, "ana")
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        OTHER_YOUTUBE_URL,
        duration_seconds=600,
    )
    request = RequestDuetUseCase(events, participations, bans, songs, duets).execute(
        RequestDuetCommand(
            event_id=event.id, song_id=song.id, requester_id=ana, now=BEFORE_DEADLINE
        )
    )
    assert request.status is DuetStatus.PENDING

    answered = AnswerDuetUseCase(events, songs, duets).execute(
        AnswerDuetCommand(
            event_id=event.id,
            request_id=request.id,
            owner_id=marie,
            status=DuetStatus.ACCEPTED,
            now=BEFORE_DEADLINE,
        )
    )

    assert answered.status is DuetStatus.ACCEPTED
    ana_budget = GetBudgetUseCase(events, participations, songs).execute(
        GetBudgetQuery(event_id=event.id, participant_id=ana, now=BEFORE_DEADLINE)
    )
    assert ana_budget.used_seconds == 0
