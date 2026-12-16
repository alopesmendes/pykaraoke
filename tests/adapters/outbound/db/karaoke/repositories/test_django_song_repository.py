import uuid
from datetime import UTC, datetime, timedelta

import pytest
from django.db import IntegrityError

from adapters.outbound.db.karaoke.models.duet_request_model import DuetRequestModel
from adapters.outbound.db.karaoke.models.event_model import EventModel
from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.models.song_model import SongModel
from adapters.outbound.db.karaoke.repositories.django_duet_request_repository import (
    DjangoDuetRequestRepository,
)
from adapters.outbound.db.karaoke.repositories.django_event_repository import DjangoEventRepository
from adapters.outbound.db.karaoke.repositories.django_song_repository import DjangoSongRepository
from domain.karaoke.entities.duet_request_entity import DuetRequest, DuetStatus
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.entities.song_entity import Song, SongProvider
from domain.karaoke.exceptions.duet_request_exceptions import DuetAlreadyRequested
from domain.karaoke.exceptions.song_exceptions import SongAlreadyAdded

pytestmark = pytest.mark.django_db

START = datetime(2027, 1, 10, 20, 0, tzinfo=UTC)


def make_event(duration_minutes=180) -> Event:
    event = Event(
        id=uuid.uuid4(),
        title="Karaoke",
        place="Chez Marie",
        starts_at=START,
        capacity=5,
        signup_deadline=START - timedelta(days=1),
        duration_minutes=duration_minutes,
    )
    DjangoEventRepository().add(event)
    return event


def make_person(pseudo: str) -> uuid.UUID:
    person_id = uuid.uuid4()
    ParticipantModel.objects.create(
        id=person_id, fullname=pseudo.title(), pseudo=pseudo, created_at=START
    )
    return person_id


def make_song(
    event, owner_id, external_id="dQw4w9WgXcQ", *, added_in=0, provider=SongProvider.YOUTUBE
):
    song = Song(
        id=uuid.uuid4(),
        event_id=event.id,
        owner_id=owner_id,
        provider=provider,
        external_id=external_id,
        url=f"https://youtu.be/{external_id}",
        title="Never Gonna",
        duration_seconds=213,
        added_at=START + timedelta(seconds=added_in),
    )
    DjangoSongRepository().add(song)
    return song


def test_event_length_is_stored_and_read_back():
    event = make_event(duration_minutes=150)
    assert DjangoEventRepository().get(event.id).duration_minutes == 150


def test_a_song_round_trips_through_the_repository():
    event = make_event()
    owner = make_person("marie")
    saved = make_song(event, owner)

    loaded = DjangoSongRepository().get(saved.id)

    assert loaded == saved


def test_the_same_video_twice_in_one_event_is_refused_with_the_existing_id():
    event = make_event()
    owner = make_person("marie")
    first = make_song(event, owner)

    with pytest.raises(SongAlreadyAdded) as refused:
        make_song(event, make_person("ana"))

    assert refused.value.song_id == first.id


def test_the_database_itself_refuses_a_duplicate_song():
    event = make_event()
    owner = make_person("marie")
    make_song(event, owner)

    with pytest.raises(IntegrityError):
        SongModel.objects.create(
            id=uuid.uuid4(),
            event_id=event.id,
            owner_id=make_person("ana"),
            provider="youtube",
            external_id="dQw4w9WgXcQ",
            url="https://youtu.be/dQw4w9WgXcQ",
            title="Again",
            duration_seconds=10,
            added_at=START,
        )


def test_the_same_video_may_be_in_two_events():
    owner = make_person("marie")
    make_song(make_event(), owner)
    make_song(make_event(), owner)  # no error


def test_the_same_id_on_two_providers_is_two_songs():
    event = make_event()
    owner = make_person("marie")
    make_song(event, owner, external_id="4uLU6hMCjMI75M1A2tKUQC", provider=SongProvider.SPOTIFY)
    make_song(event, owner, external_id="4uLU6hMCjMI75M1A2tKUQC", provider=SongProvider.YOUTUBE)


def test_list_page_returns_one_page_in_the_order_added():
    event = make_event()
    owner = make_person("marie")
    songs = [make_song(event, owner, f"aaaaaaaaaa{n}", added_in=n) for n in range(5)]
    repo = DjangoSongRepository()

    page = repo.list_page(event.id, limit=2, offset=2)

    assert [s.id for s in page] == [songs[2].id, songs[3].id]
    assert repo.count(event.id) == 5


def test_list_for_owner_leaves_out_other_singers():
    event = make_event()
    marie, ana = make_person("marie"), make_person("ana")
    mine = make_song(event, marie, "aaaaaaaaaa1")
    make_song(event, ana, "aaaaaaaaaa2")

    assert [s.id for s in DjangoSongRepository().list_for_owner(event.id, marie)] == [mine.id]


def test_delete_for_event_leaves_other_events_alone():
    owner = make_person("marie")
    gone_event, kept_event = make_event(), make_event()
    make_song(gone_event, owner, "aaaaaaaaaa1")
    kept = make_song(kept_event, owner, "aaaaaaaaaa2")

    DjangoSongRepository().delete_for_event(gone_event.id)

    assert DjangoSongRepository().list_for_event(gone_event.id) == []
    assert [s.id for s in DjangoSongRepository().list_for_event(kept_event.id)] == [kept.id]


def test_deleting_an_event_cascades_to_its_songs_and_duets():
    event = make_event()
    owner = make_person("marie")
    song = make_song(event, owner)
    DjangoDuetRequestRepository().add(
        DuetRequest(
            id=uuid.uuid4(),
            song_id=song.id,
            requester_id=make_person("ana"),
            status=DuetStatus.PENDING,
            created_at=START,
        )
    )

    EventModel.objects.filter(id=event.id).delete()

    assert not SongModel.objects.filter(id=song.id).exists()
    assert not DuetRequestModel.objects.exists()


def test_asking_for_the_same_duet_twice_is_refused():
    event = make_event()
    song = make_song(event, make_person("marie"))
    requester = make_person("ana")
    repo = DjangoDuetRequestRepository()
    repo.add(
        DuetRequest(
            id=uuid.uuid4(),
            song_id=song.id,
            requester_id=requester,
            status=DuetStatus.PENDING,
            created_at=START,
        )
    )

    with pytest.raises(DuetAlreadyRequested):
        repo.add(
            DuetRequest(
                id=uuid.uuid4(),
                song_id=song.id,
                requester_id=requester,
                status=DuetStatus.PENDING,
                created_at=START,
            )
        )


def test_a_duet_answer_is_saved():
    event = make_event()
    song = make_song(event, make_person("marie"))
    repo = DjangoDuetRequestRepository()
    request = DuetRequest(
        id=uuid.uuid4(),
        song_id=song.id,
        requester_id=make_person("ana"),
        status=DuetStatus.PENDING,
        created_at=START,
    )
    repo.add(request)

    repo.update(
        DuetRequest(
            id=request.id,
            song_id=request.song_id,
            requester_id=request.requester_id,
            status=DuetStatus.ACCEPTED,
            created_at=START,
        )
    )

    assert repo.get(request.id).status is DuetStatus.ACCEPTED
