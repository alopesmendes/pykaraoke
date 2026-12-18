import uuid

import pytest

from application.karaoke.commands.playlist.answer_duet_command import AnswerDuetCommand
from application.karaoke.commands.playlist.request_duet_command import RequestDuetCommand
from application.karaoke.use_cases.playlist.answer_duet_use_case import AnswerDuetUseCase
from application.karaoke.use_cases.playlist.request_duet_use_case import RequestDuetUseCase
from domain.karaoke.entities.duet_request_entity import DuetStatus
from domain.karaoke.exceptions.duet_request_exceptions import DuetRequestNotFound
from domain.karaoke.exceptions.song_exceptions import NotSongOwner
from tests.fakes.builders.playlist_builders import BEFORE_DEADLINE, OTHER_YOUTUBE_URL, add, singer


def test_declined_duet_is_recorded_as_declined(
    events, participations, bans, songs, metadata, duets, participants, event
):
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
        duration_seconds=180,
    )
    request = RequestDuetUseCase(events, participations, bans, songs, duets).execute(
        RequestDuetCommand(
            event_id=event.id, song_id=song.id, requester_id=ana, now=BEFORE_DEADLINE
        )
    )

    answered = AnswerDuetUseCase(events, songs, duets).execute(
        AnswerDuetCommand(
            event_id=event.id,
            request_id=request.id,
            owner_id=marie,
            status=DuetStatus.DECLINED,
            now=BEFORE_DEADLINE,
        )
    )

    assert answered.status is DuetStatus.DECLINED


def test_only_the_owner_answers_a_duet(
    events, participations, bans, songs, metadata, duets, participants, event
):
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
        duration_seconds=180,
    )
    request = RequestDuetUseCase(events, participations, bans, songs, duets).execute(
        RequestDuetCommand(
            event_id=event.id, song_id=song.id, requester_id=ana, now=BEFORE_DEADLINE
        )
    )
    with pytest.raises(NotSongOwner):
        AnswerDuetUseCase(events, songs, duets).execute(
            AnswerDuetCommand(
                event_id=event.id,
                request_id=request.id,
                owner_id=ana,
                status=DuetStatus.ACCEPTED,
                now=BEFORE_DEADLINE,
            )
        )


def test_unknown_duet_request_is_not_found(events, songs, duets, event):
    with pytest.raises(DuetRequestNotFound):
        AnswerDuetUseCase(events, songs, duets).execute(
            AnswerDuetCommand(
                event_id=event.id,
                request_id=uuid.uuid4(),
                owner_id=uuid.uuid4(),
                status=DuetStatus.ACCEPTED,
                now=BEFORE_DEADLINE,
            )
        )
