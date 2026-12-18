from datetime import timedelta

import pytest

from application.karaoke.commands.playlist.answer_duet_command import AnswerDuetCommand
from application.karaoke.commands.playlist.request_duet_command import RequestDuetCommand
from application.karaoke.queries.playlist.list_playlist_query import ListPlaylistQuery
from application.karaoke.use_cases.playlist.answer_duet_use_case import AnswerDuetUseCase
from application.karaoke.use_cases.playlist.list_playlist_use_case import ListPlaylistUseCase
from application.karaoke.use_cases.playlist.request_duet_use_case import RequestDuetUseCase
from domain.karaoke.entities.duet_request_entity import DuetStatus
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.exceptions.participation_exceptions import ParticipationNotFound
from tests.fakes.builders.playlist_builders import (
    BEFORE_DEADLINE,
    OTHER_YOUTUBE_URL,
    add,
    add_person,
    seat,
    singer,
)


def test_playlist_is_paginated(
    events, participations, bans, songs, metadata, duets, participants, event
):
    marie = singer(participations, event, participants, "marie")
    for n in range(5):
        add(
            events,
            participations,
            bans,
            songs,
            metadata,
            event,
            marie,
            f"https://youtu.be/aaaaaaaaaa{n}",
            duration_seconds=60,
            title=f"Song {n}",
            now=BEFORE_DEADLINE + timedelta(seconds=n),
        )

    page = ListPlaylistUseCase(events, participations, songs, duets, participants).execute(
        ListPlaylistQuery(
            event_id=event.id, participant_id=marie, now=BEFORE_DEADLINE, page=2, page_size=2
        )
    )

    assert page.count == 5
    assert [item.song.title for item in page.items] == ["Song 2", "Song 3"]
    assert page.page == 2
    assert page.page_size == 2


def test_playlist_past_the_last_page_is_empty_but_counts_the_total(
    events, participations, bans, songs, metadata, duets, participants, event
):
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
        duration_seconds=60,
    )

    page = ListPlaylistUseCase(events, participations, songs, duets, participants).execute(
        ListPlaylistQuery(
            event_id=event.id, participant_id=marie, now=BEFORE_DEADLINE, page=9, page_size=20
        )
    )

    assert page.count == 1
    assert page.items == []


def test_playlist_marks_own_songs_and_lists_accepted_co_singers(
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
    AnswerDuetUseCase(events, songs, duets).execute(
        AnswerDuetCommand(
            event_id=event.id,
            request_id=request.id,
            owner_id=marie,
            status=DuetStatus.ACCEPTED,
            now=BEFORE_DEADLINE,
        )
    )

    page = ListPlaylistUseCase(events, participations, songs, duets, participants).execute(
        ListPlaylistQuery(event_id=event.id, participant_id=ana, now=BEFORE_DEADLINE)
    )

    item = page.items[0]
    assert item.owner_pseudo == "marie"
    assert item.is_mine is False
    assert item.co_singers == ["ana"]


def test_only_going_people_can_read_the_playlist(
    events, participations, songs, duets, participants, event
):
    not_going = seat(
        participations, event, add_person(participants, "ana"), intent=Intent.NOT_GOING
    )
    with pytest.raises(ParticipationNotFound):
        ListPlaylistUseCase(events, participations, songs, duets, participants).execute(
            ListPlaylistQuery(event_id=event.id, participant_id=not_going, now=BEFORE_DEADLINE)
        )


def test_waiting_but_going_people_can_read_the_playlist(
    events, participations, songs, duets, participants, event
):
    waiting = seat(
        participations, event, add_person(participants, "ana"), placement=Placement.WAITING
    )
    page = ListPlaylistUseCase(events, participations, songs, duets, participants).execute(
        ListPlaylistQuery(event_id=event.id, participant_id=waiting, now=BEFORE_DEADLINE)
    )
    assert page.count == 0
