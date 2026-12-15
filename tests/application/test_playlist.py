import uuid
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from application.karaoke.interfaces import SongMetadata
from application.karaoke.services import (
    add_song,
    answer_duet,
    create_event,
    delete_song,
    get_budget,
    list_playlist,
    remove_playlist,
    request_duet,
    update_song,
    withdraw_if_not_singing,
    withdraw_songs,
)
from domain.karaoke.entities import (
    DuetStatus,
    Event,
    Intent,
    Participant,
    Participation,
    Placement,
    SongProvider,
)
from domain.karaoke.exceptions import (
    BannedFromEvent,
    CannotDuetOwnSong,
    DuetAlreadyRequested,
    DuetRequestNotFound,
    DurationRequired,
    EventClosed,
    InvalidEvent,
    InvalidSongDuration,
    InvalidSongUrl,
    NotASinger,
    NotSongOwner,
    ParticipationNotFound,
    SongAlreadyAdded,
    SongNotFound,
    TimeShareReached,
)

START = datetime(2027, 1, 10, 20, 0, tzinfo=UTC)
DEADLINE = START - timedelta(days=1)
BEFORE_DEADLINE = DEADLINE - timedelta(days=2)
AFTER_DEADLINE = DEADLINE + timedelta(hours=1)
AFTER_START = START + timedelta(hours=1)

YOUTUBE_ID = "dQw4w9WgXcQ"
YOUTUBE_URL = f"https://www.youtube.com/watch?v={YOUTUBE_ID}"
SPOTIFY_ID = "4uLU6hMCjMI75M1A2tKUQC"
SPOTIFY_URL = f"https://open.spotify.com/track/{SPOTIFY_ID}"


@pytest.fixture
def event(events):
    """An event of 180 minutes for 3 singers, with a sign-up deadline in the past."""
    return add_event(events, capacity=3, duration_minutes=180)


def add_event(events, *, capacity=3, duration_minutes=180, starts_at=START, deadline=None):
    new = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=starts_at,
        capacity=capacity,
        signup_deadline=deadline or starts_at - timedelta(days=1),
        duration_minutes=duration_minutes,
    )
    events.add(new)
    return new


def add_person(participants, pseudo: str) -> uuid.UUID:
    person = Participant(id=uuid.uuid4(), fullname=pseudo.title(), pseudo=pseudo, created_at=START)
    participants.add_with_password(person, "hash")
    return person.id


def seat(participations, event, who, *, intent=Intent.GOING, placement=Placement.ACCEPTED):
    """Give a participant a place directly, so a test starts from a known roster."""
    participations.add(
        Participation(
            id=uuid.uuid4(),
            event_id=event.id,
            participant_id=who,
            intent=intent,
            placement=placement,
            invites=0,
            signed_up_at=START - timedelta(days=5),
        )
    )
    return who


def singer(participations, event, participants, pseudo):
    return seat(participations, event, add_person(participants, pseudo))


def add(events, participations, bans, songs, metadata, event, who, url, *, now=None, **kwargs):
    return add_song(
        events,
        participations,
        bans,
        songs,
        metadata,
        event_id=event.id,
        owner_id=who,
        url=url,
        now=now or BEFORE_DEADLINE,
        **kwargs,
    )


def known_track(metadata, provider, external_id, seconds, title="Track"):
    metadata.tracks[(provider, external_id)] = SongMetadata(title=title, duration_seconds=seconds)


# ---------------------------------------------------------------------------
# Event length: the admin sets it at creation
# ---------------------------------------------------------------------------


def test_admin_sets_the_event_length(events):
    created = create_event(
        events,
        title="Karaoke",
        place="Chez Marie",
        starts_at=START,
        capacity=3,
        duration_minutes=150,
    )
    assert created.duration_minutes == 150


def test_event_length_below_one_minute_is_refused(events):
    with pytest.raises(InvalidEvent):
        create_event(events, title="K", place="P", starts_at=START, capacity=3, duration_minutes=0)


# ---------------------------------------------------------------------------
# Adding songs: who may, the lookup, the soft limit, duplicates
# ---------------------------------------------------------------------------


def test_accepted_going_singer_adds_a_song_with_the_looked_up_length(
    events, participations, bans, songs, metadata, participants, event
):
    known_track(metadata, SongProvider.YOUTUBE, YOUTUBE_ID, 213, "Never Gonna")
    who = singer(participations, event, participants, "marie")

    song = add(events, participations, bans, songs, metadata, event, who, YOUTUBE_URL)

    assert song.duration_seconds == 213
    assert song.title == "Never Gonna"
    assert song.provider is SongProvider.YOUTUBE
    assert song.external_id == YOUTUBE_ID


def test_waiting_singer_cannot_add_a_song(
    events, participations, bans, songs, metadata, participants, event
):
    who = seat(participations, event, add_person(participants, "ana"), placement=Placement.WAITING)
    with pytest.raises(NotASinger):
        add(events, participations, bans, songs, metadata, event, who, YOUTUBE_URL)


def test_not_going_singer_cannot_add_a_song(
    events, participations, bans, songs, metadata, participants, event
):
    who = seat(participations, event, add_person(participants, "ana"), intent=Intent.NOT_GOING)
    with pytest.raises(NotASinger):
        add(events, participations, bans, songs, metadata, event, who, YOUTUBE_URL)


def test_non_participant_cannot_add_a_song(events, participations, bans, songs, metadata, event):
    with pytest.raises(ParticipationNotFound):
        add(events, participations, bans, songs, metadata, event, uuid.uuid4(), YOUTUBE_URL)


def test_banned_singer_cannot_add_a_song(
    events, participations, bans, songs, metadata, participants, event
):
    from domain.karaoke.entities import Ban

    who = singer(participations, event, participants, "marie")
    bans.add(Ban(participant_id=who, event_id=event.id, created_at=START))
    with pytest.raises(BannedFromEvent):
        add(events, participations, bans, songs, metadata, event, who, YOUTUBE_URL)


def test_closed_event_refuses_a_song(events, participations, bans, songs, metadata, participants):
    event = add_event(events, starts_at=START)
    who = singer(participations, event, participants, "marie")
    with pytest.raises(EventClosed):
        add(events, participations, bans, songs, metadata, event, who, YOUTUBE_URL, now=AFTER_START)


def test_invalid_link_is_refused(
    events, participations, bans, songs, metadata, participants, event
):
    who = singer(participations, event, participants, "marie")
    with pytest.raises(InvalidSongUrl):
        add(events, participations, bans, songs, metadata, event, who, "https://example.com/x")


def test_same_song_again_is_refused_with_the_existing_id(
    events, participations, bans, songs, metadata, participants, event
):
    known_track(metadata, SongProvider.YOUTUBE, YOUTUBE_ID, 200)
    marie = singer(participations, event, participants, "marie")
    ana = singer(participations, event, participants, "ana")
    first = add(events, participations, bans, songs, metadata, event, marie, YOUTUBE_URL)

    with pytest.raises(SongAlreadyAdded) as refused:
        add(events, participations, bans, songs, metadata, event, ana, YOUTUBE_URL)

    assert refused.value.song_id == first.id


def test_same_video_in_another_link_form_is_the_same_song(
    events, participations, bans, songs, metadata, participants, event
):
    known_track(metadata, SongProvider.YOUTUBE, YOUTUBE_ID, 200)
    marie = singer(participations, event, participants, "marie")
    ana = singer(participations, event, participants, "ana")
    add(events, participations, bans, songs, metadata, event, marie, YOUTUBE_URL)

    with pytest.raises(SongAlreadyAdded):
        add(
            events,
            participations,
            bans,
            songs,
            metadata,
            event,
            ana,
            f"https://youtu.be/{YOUTUBE_ID}",
        )


def test_manual_length_is_used_when_the_lookup_fails(
    events, participations, bans, songs, metadata, participants, event
):
    who = singer(participations, event, participants, "marie")
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        who,
        SPOTIFY_URL,
        duration_seconds=180,
        title="Typed by hand",
    )
    assert song.duration_seconds == 180
    assert song.title == "Typed by hand"


def test_no_lookup_and_no_length_is_refused_with_duration_required(
    events, participations, bans, songs, metadata, participants, event
):
    who = singer(participations, event, participants, "marie")
    with pytest.raises(DurationRequired):
        add(events, participations, bans, songs, metadata, event, who, SPOTIFY_URL)


def test_manual_length_outside_the_bounds_is_refused(
    events, participations, bans, songs, metadata, participants, event
):
    who = singer(participations, event, participants, "marie")
    with pytest.raises(InvalidSongDuration):
        add(
            events,
            participations,
            bans,
            songs,
            metadata,
            event,
            who,
            SPOTIFY_URL,
            duration_seconds=5,
        )


def test_soft_limit_lets_the_crossing_song_in_then_refuses_the_next(
    events, participations, bans, songs, metadata, participants
):
    # 180 minutes for 3 singers gives each a 3600-second share.
    event = add_event(events, capacity=3, duration_minutes=180)
    who = singer(participations, event, participants, "marie")
    known_track(metadata, SongProvider.SPOTIFY, SPOTIFY_ID, 3000)
    add(events, participations, bans, songs, metadata, event, who, SPOTIFY_URL)
    # 3000 is below the share, so this 1000-second song goes over it, and that is allowed.
    add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        who,
        "https://youtu.be/aaaaaaaaaaa",
        duration_seconds=1000,
        title="Big one",
    )
    # Now the singer is at 4000, over the share of 3600: the next song is refused.
    with pytest.raises(TimeShareReached):
        add(
            events,
            participations,
            bans,
            songs,
            metadata,
            event,
            who,
            "https://youtu.be/bbbbbbbbbbb",
            duration_seconds=60,
        )


def test_share_before_the_deadline_uses_capacity(
    events, participations, bans, songs, metadata, participants
):
    # Before the deadline, 3 is the number of singers even with 1 accepted.
    event = add_event(events, capacity=3, duration_minutes=60, deadline=AFTER_START)
    who = singer(participations, event, participants, "marie")
    add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        who,
        SPOTIFY_URL,
        duration_seconds=1200,
        now=BEFORE_DEADLINE,
    )
    # Share is 3600 / 3 = 1200 seconds: at the share, so refused.
    with pytest.raises(TimeShareReached):
        add(
            events,
            participations,
            bans,
            songs,
            metadata,
            event,
            who,
            "https://youtu.be/ccccccccccc",
            duration_seconds=60,
            now=BEFORE_DEADLINE,
        )


# ---------------------------------------------------------------------------
# Owner-only changes
# ---------------------------------------------------------------------------


def test_owner_can_change_the_title_and_length_of_their_song(
    events, participations, bans, songs, metadata, participants, event
):
    who = singer(participations, event, participants, "marie")
    song = add(
        events, participations, bans, songs, metadata, event, who, SPOTIFY_URL, duration_seconds=180
    )

    updated = update_song(
        events,
        participations,
        bans,
        songs,
        metadata,
        event_id=event.id,
        song_id=song.id,
        owner_id=who,
        now=BEFORE_DEADLINE,
        duration_seconds=200,
        title="Renamed",
    )

    assert updated.duration_seconds == 200
    assert updated.title == "Renamed"


def test_another_singer_cannot_change_a_song(
    events, participations, bans, songs, metadata, participants, event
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
        SPOTIFY_URL,
        duration_seconds=180,
    )

    with pytest.raises(NotSongOwner):
        update_song(
            events,
            participations,
            bans,
            songs,
            metadata,
            event_id=event.id,
            song_id=song.id,
            owner_id=ana,
            now=BEFORE_DEADLINE,
            title="Mine now",
        )


def test_another_singer_cannot_delete_a_song(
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
        SPOTIFY_URL,
        duration_seconds=180,
    )

    with pytest.raises(NotSongOwner):
        delete_song(
            events,
            songs,
            duets,
            event_id=event.id,
            song_id=song.id,
            owner_id=ana,
            now=BEFORE_DEADLINE,
        )
    assert songs.get(song.id) is not None


def test_owner_deletes_their_song_and_its_duet_requests(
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
        SPOTIFY_URL,
        duration_seconds=180,
    )
    request_duet(
        events,
        participations,
        bans,
        songs,
        duets,
        event_id=event.id,
        song_id=song.id,
        requester_id=ana,
        now=BEFORE_DEADLINE,
    )

    delete_song(
        events,
        songs,
        duets,
        event_id=event.id,
        song_id=song.id,
        owner_id=marie,
        now=BEFORE_DEADLINE,
    )

    assert songs.get(song.id) is None
    assert duets.list_for_songs([song.id]) == []


def test_changing_the_link_to_a_song_already_there_is_refused(
    events, participations, bans, songs, metadata, participants, event
):
    known_track(metadata, SongProvider.YOUTUBE, YOUTUBE_ID, 200)
    marie = singer(participations, event, participants, "marie")
    first = add(events, participations, bans, songs, metadata, event, marie, YOUTUBE_URL)
    second = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        SPOTIFY_URL,
        duration_seconds=90,
    )

    with pytest.raises(SongAlreadyAdded) as refused:
        update_song(
            events,
            participations,
            bans,
            songs,
            metadata,
            event_id=event.id,
            song_id=second.id,
            owner_id=marie,
            now=BEFORE_DEADLINE,
            url=YOUTUBE_URL,
        )
    assert refused.value.song_id == first.id


def test_a_song_in_another_event_is_not_found_here(
    events, participations, bans, songs, metadata, duets, participants, event
):
    marie = singer(participations, event, participants, "marie")
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        SPOTIFY_URL,
        duration_seconds=180,
    )
    other = add_event(events, starts_at=START + timedelta(days=30))

    with pytest.raises(SongNotFound):
        delete_song(
            events,
            songs,
            duets,
            event_id=other.id,
            song_id=song.id,
            owner_id=marie,
            now=BEFORE_DEADLINE,
        )


# ---------------------------------------------------------------------------
# The playlist and the budget: read by going people only, paginated
# ---------------------------------------------------------------------------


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

    page = list_playlist(
        events,
        participations,
        songs,
        duets,
        participants,
        event_id=event.id,
        participant_id=marie,
        now=BEFORE_DEADLINE,
        page=2,
        page_size=2,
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
        SPOTIFY_URL,
        duration_seconds=60,
    )

    page = list_playlist(
        events,
        participations,
        songs,
        duets,
        participants,
        event_id=event.id,
        participant_id=marie,
        now=BEFORE_DEADLINE,
        page=9,
        page_size=20,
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
        SPOTIFY_URL,
        duration_seconds=180,
    )
    request = request_duet(
        events,
        participations,
        bans,
        songs,
        duets,
        event_id=event.id,
        song_id=song.id,
        requester_id=ana,
        now=BEFORE_DEADLINE,
    )
    answer_duet(
        events,
        songs,
        duets,
        event_id=event.id,
        request_id=request.id,
        owner_id=marie,
        status=DuetStatus.ACCEPTED,
        now=BEFORE_DEADLINE,
    )

    page = list_playlist(
        events,
        participations,
        songs,
        duets,
        participants,
        event_id=event.id,
        participant_id=ana,
        now=BEFORE_DEADLINE,
    )

    item = page.items[0]
    assert item.owner_pseudo == "marie"
    assert item.is_mine is False
    assert item.co_singers == ["ana"]


def test_only_going_people_can_read_the_playlist(
    events, participations, bans, songs, metadata, duets, participants, event
):
    not_going = seat(
        participations, event, add_person(participants, "ana"), intent=Intent.NOT_GOING
    )
    with pytest.raises(ParticipationNotFound):
        list_playlist(
            events,
            participations,
            songs,
            duets,
            participants,
            event_id=event.id,
            participant_id=not_going,
            now=BEFORE_DEADLINE,
        )


def test_waiting_but_going_people_can_read_the_playlist(
    events, participations, bans, songs, metadata, duets, participants, event
):
    waiting = seat(
        participations, event, add_person(participants, "ana"), placement=Placement.WAITING
    )
    page = list_playlist(
        events,
        participations,
        songs,
        duets,
        participants,
        event_id=event.id,
        participant_id=waiting,
        now=BEFORE_DEADLINE,
    )
    assert page.count == 0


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
        SPOTIFY_URL,
        duration_seconds=600,
    )

    budget = get_budget(
        events,
        participations,
        songs,
        event_id=event.id,
        participant_id=marie,
        now=BEFORE_DEADLINE,
    )

    assert budget.event_seconds == 180 * 60
    assert budget.singers == 3
    assert budget.share_seconds == 3600
    assert budget.used_seconds == 600
    assert budget.remaining_share_seconds == 3000
    assert budget.event_remaining_seconds == 180 * 60 - 600
    assert budget.approx_songs == 3600 // 210


def test_budget_after_the_deadline_uses_the_accepted_going_count(
    events, participations, bans, songs, metadata, participants
):
    event = add_event(events, capacity=6, duration_minutes=120)
    marie = singer(participations, event, participants, "marie")
    singer(participations, event, participants, "ana")
    seat(participations, event, add_person(participants, "bob"), placement=Placement.WAITING)

    budget = get_budget(
        events,
        participations,
        songs,
        event_id=event.id,
        participant_id=marie,
        now=AFTER_DEADLINE,
    )

    assert budget.singers == 2
    assert budget.share_seconds == 120 * 60 // 2


def test_budget_is_not_visible_to_a_not_going_person(
    events, participations, bans, songs, metadata, participants, event
):
    not_going = seat(
        participations, event, add_person(participants, "ana"), intent=Intent.NOT_GOING
    )
    with pytest.raises(ParticipationNotFound):
        get_budget(
            events,
            participations,
            songs,
            event_id=event.id,
            participant_id=not_going,
            now=BEFORE_DEADLINE,
        )


# ---------------------------------------------------------------------------
# Duets: request, owner answers, the song's time stays with the owner
# ---------------------------------------------------------------------------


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
        SPOTIFY_URL,
        duration_seconds=600,
    )
    request = request_duet(
        events,
        participations,
        bans,
        songs,
        duets,
        event_id=event.id,
        song_id=song.id,
        requester_id=ana,
        now=BEFORE_DEADLINE,
    )
    assert request.status is DuetStatus.PENDING

    answered = answer_duet(
        events,
        songs,
        duets,
        event_id=event.id,
        request_id=request.id,
        owner_id=marie,
        status=DuetStatus.ACCEPTED,
        now=BEFORE_DEADLINE,
    )

    assert answered.status is DuetStatus.ACCEPTED
    ana_budget = get_budget(
        events, participations, songs, event_id=event.id, participant_id=ana, now=BEFORE_DEADLINE
    )
    assert ana_budget.used_seconds == 0


def test_a_singer_at_their_share_can_still_ask_for_a_duet(
    events, participations, bans, songs, metadata, duets, participants
):
    event = add_event(events, capacity=2, duration_minutes=60)  # share: 1800 seconds each
    marie = singer(participations, event, participants, "marie")
    ana = singer(participations, event, participants, "ana")
    known_track(metadata, SongProvider.SPOTIFY, SPOTIFY_ID, 1800)
    add(events, participations, bans, songs, metadata, event, ana, SPOTIFY_URL)
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        "https://youtu.be/aaaaaaaaaaa",
        duration_seconds=60,
    )

    request = request_duet(
        events,
        participations,
        bans,
        songs,
        duets,
        event_id=event.id,
        song_id=song.id,
        requester_id=ana,
        now=BEFORE_DEADLINE,
    )
    assert request.song_id == song.id
    assert request.status is DuetStatus.PENDING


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
        SPOTIFY_URL,
        duration_seconds=180,
    )
    request = request_duet(
        events,
        participations,
        bans,
        songs,
        duets,
        event_id=event.id,
        song_id=song.id,
        requester_id=ana,
        now=BEFORE_DEADLINE,
    )

    answered = answer_duet(
        events,
        songs,
        duets,
        event_id=event.id,
        request_id=request.id,
        owner_id=marie,
        status=DuetStatus.DECLINED,
        now=BEFORE_DEADLINE,
    )

    assert answered.status is DuetStatus.DECLINED


def test_owner_cannot_duet_their_own_song(
    events, participations, bans, songs, metadata, duets, participants, event
):
    marie = singer(participations, event, participants, "marie")
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        SPOTIFY_URL,
        duration_seconds=180,
    )
    with pytest.raises(CannotDuetOwnSong):
        request_duet(
            events,
            participations,
            bans,
            songs,
            duets,
            event_id=event.id,
            song_id=song.id,
            requester_id=marie,
            now=BEFORE_DEADLINE,
        )


def test_asking_twice_for_the_same_duet_is_refused(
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
        SPOTIFY_URL,
        duration_seconds=180,
    )
    request_duet(
        events,
        participations,
        bans,
        songs,
        duets,
        event_id=event.id,
        song_id=song.id,
        requester_id=ana,
        now=BEFORE_DEADLINE,
    )
    with pytest.raises(DuetAlreadyRequested):
        request_duet(
            events,
            participations,
            bans,
            songs,
            duets,
            event_id=event.id,
            song_id=song.id,
            requester_id=ana,
            now=BEFORE_DEADLINE,
        )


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
        SPOTIFY_URL,
        duration_seconds=180,
    )
    request = request_duet(
        events,
        participations,
        bans,
        songs,
        duets,
        event_id=event.id,
        song_id=song.id,
        requester_id=ana,
        now=BEFORE_DEADLINE,
    )
    with pytest.raises(NotSongOwner):
        answer_duet(
            events,
            songs,
            duets,
            event_id=event.id,
            request_id=request.id,
            owner_id=ana,
            status=DuetStatus.ACCEPTED,
            now=BEFORE_DEADLINE,
        )


def test_unknown_duet_request_is_not_found(events, songs, duets, event):
    with pytest.raises(DuetRequestNotFound):
        answer_duet(
            events,
            songs,
            duets,
            event_id=event.id,
            request_id=uuid.uuid4(),
            owner_id=uuid.uuid4(),
            status=DuetStatus.ACCEPTED,
            now=BEFORE_DEADLINE,
        )


def test_a_not_singing_person_cannot_ask_for_a_duet(
    events, participations, bans, songs, metadata, duets, participants, event
):
    marie = singer(participations, event, participants, "marie")
    waiting = seat(
        participations, event, add_person(participants, "ana"), placement=Placement.WAITING
    )
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        SPOTIFY_URL,
        duration_seconds=180,
    )
    with pytest.raises(NotASinger):
        request_duet(
            events,
            participations,
            bans,
            songs,
            duets,
            event_id=event.id,
            song_id=song.id,
            requester_id=waiting,
            now=BEFORE_DEADLINE,
        )


# ---------------------------------------------------------------------------
# Leaving the night: songs and duets go with the place
# ---------------------------------------------------------------------------


def test_going_not_going_removes_the_songs_and_duets_of_that_person(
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
        SPOTIFY_URL,
        duration_seconds=180,
    )
    request_duet(
        events,
        participations,
        bans,
        songs,
        duets,
        event_id=event.id,
        song_id=song.id,
        requester_id=ana,
        now=BEFORE_DEADLINE,
    )

    withdraw_songs(
        events, songs, duets, participant_id=marie, event_id=event.id, now=BEFORE_DEADLINE
    )

    assert songs.list_for_event(event.id) == []
    assert duets.list_for_songs([song.id]) == []


def test_withdraw_does_not_touch_closed_events(
    events, participations, bans, songs, metadata, duets, participants
):
    past = add_event(events, starts_at=START)
    marie = singer(participations, past, participants, "marie")
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        past,
        marie,
        SPOTIFY_URL,
        duration_seconds=180,
        now=BEFORE_DEADLINE,
    )

    withdraw_songs(events, songs, duets, participant_id=marie, event_id=past.id, now=AFTER_START)

    assert songs.get(song.id) is not None


# ---------------------------------------------------------------------------
# Deleting an event takes its songs and duets (composition runs both in one transaction)
# ---------------------------------------------------------------------------


def test_remove_playlist_clears_its_songs_and_duet_requests(
    events, participations, bans, songs, metadata, duets, participants
):
    event = add_event(events, starts_at=START + timedelta(days=3))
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
        SPOTIFY_URL,
        duration_seconds=180,
    )
    request_duet(
        events,
        participations,
        bans,
        songs,
        duets,
        event_id=event.id,
        song_id=song.id,
        requester_id=ana,
        now=BEFORE_DEADLINE,
    )

    remove_playlist(songs, duets, event_id=event.id)

    assert songs.list_for_event(event.id) == []
    assert duets.list_for_songs([song.id]) == []


def test_leaving_removes_the_duet_requests_the_leaver_made_on_other_songs(
    events, participations, bans, songs, metadata, duets, participants
):
    event = add_event(events, capacity=3, duration_minutes=180)
    marie = singer(participations, event, participants, "marie")
    ana = singer(participations, event, participants, "ana")
    marie_song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        SPOTIFY_URL,
        duration_seconds=180,
    )
    request = request_duet(
        events,
        participations,
        bans,
        songs,
        duets,
        event_id=event.id,
        song_id=marie_song.id,
        requester_id=ana,
        now=BEFORE_DEADLINE,
    )

    withdraw_songs(events, songs, duets, participant_id=ana, now=BEFORE_DEADLINE, event_id=event.id)

    assert duets.get(request.id) is None
    assert songs.get(marie_song.id) is not None


@pytest.mark.parametrize(
    ("intent", "placement"),
    [(Intent.NOT_GOING, Placement.ACCEPTED), (Intent.GOING, Placement.REFUSED)],
)
def test_not_going_or_refused_loses_the_songs(
    events, participations, bans, songs, metadata, duets, participants, event, intent, placement
):
    marie = singer(participations, event, participants, "marie")
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        SPOTIFY_URL,
        duration_seconds=180,
    )
    row = participations.get(event.id, marie)
    participations.update(replace(row, intent=intent, placement=placement))

    withdraw_if_not_singing(
        events,
        participations,
        songs,
        duets,
        event_id=event.id,
        participant_id=marie,
        now=BEFORE_DEADLINE,
    )

    assert songs.get(song.id) is None


def test_going_and_accepted_keeps_the_songs(
    events, participations, bans, songs, metadata, duets, participants, event
):
    marie = singer(participations, event, participants, "marie")
    song = add(
        events,
        participations,
        bans,
        songs,
        metadata,
        event,
        marie,
        SPOTIFY_URL,
        duration_seconds=180,
    )

    withdraw_if_not_singing(
        events,
        participations,
        songs,
        duets,
        event_id=event.id,
        participant_id=marie,
        now=BEFORE_DEADLINE,
    )

    assert songs.get(song.id) is not None
