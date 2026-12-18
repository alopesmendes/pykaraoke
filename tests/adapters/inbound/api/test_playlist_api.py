from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from adapters.outbound.db.karaoke.models.duet_request_model import DuetRequestModel
from adapters.outbound.db.karaoke.models.event_model import EventModel
from adapters.outbound.db.karaoke.models.song_model import SongModel
from domain.karaoke.exceptions.song_exceptions import SongLookupFailed
from pykaraoke.composition import playlist_composition

pytestmark = pytest.mark.django_db

PASSWORD = "Karaoke-night-1"
YOUTUBE = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
OTHER_YOUTUBE = "https://www.youtube.com/watch?v=9bZkp7q19f0"
SPOTIFY = "https://open.spotify.com/track/4uLU6hMCjMI75M1A2tKUQC"


class SecureAPIClient(APIClient):
    """Production redirects plain HTTP to HTTPS, so the tests talk HTTPS by default."""

    def generic(self, method, path, data="", content_type="application/octet-stream", **extra):
        extra.setdefault("secure", True)
        return super().generic(method, path, data, content_type, **extra)


class _NoLookup:
    """Stands in for the YouTube lookup: every track is unknown."""

    def fetch(self, _provider, external_id):
        raise SongLookupFailed(external_id)


@pytest.fixture(autouse=True)
def no_lookup(monkeypatch):
    """Never call YouTube from the tests, whatever key the environment holds."""
    monkeypatch.setattr(playlist_composition, "song_metadata_gateway", lambda: _NoLookup())


def sign_up(pseudo: str) -> dict:
    response = SecureAPIClient().post(
        reverse("auth-sign-up"),
        {"fullname": f"{pseudo.title()} Curie", "pseudo": pseudo, "password": PASSWORD},
        format="json",
        secure=True,
    )
    assert response.status_code == 201
    return response.json()


def as_user(pseudo: str) -> tuple[SecureAPIClient, str]:
    body = sign_up(pseudo)
    client = SecureAPIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {body['access_token']}")
    return client, body["participant_id"]


def create_event(
    admin,
    *,
    deadline_in=timedelta(hours=-1),
    starts_in=timedelta(days=10),
    capacity=3,
    duration_minutes=180,
):
    now = timezone.now()
    response = admin.post(
        reverse("karaoke-admin-events"),
        {
            "title": "Karaoke du soir",
            "place": "Chez Marie",
            "starts_at": (now + starts_in).isoformat(),
            "capacity": capacity,
            "duration_minutes": duration_minutes,
            "signup_deadline": (now + deadline_in).isoformat(),
        },
        format="json",
    )
    assert response.status_code == 201, response.content
    return response.json()


def playlist_url(event_id) -> str:
    return reverse("karaoke-playlist", args=[event_id])


def add_song(client, event_id, url=OTHER_YOUTUBE, **extra):
    return client.post(
        playlist_url(event_id), {"url": url, "duration_seconds": 180, **extra}, format="json"
    )


@pytest.fixture
def admin():
    client, _ = as_user("admin")
    from adapters.outbound.db.karaoke.repositories.participant_repository_impl import (
        ParticipantRepositoryImpl,
    )

    ParticipantRepositoryImpl().grant_staff("admin")
    return client


@pytest.fixture
def marie():
    return as_user("marie")


@pytest.fixture
def ana():
    return as_user("ana")


@pytest.fixture
def bob():
    return as_user("bob")


@pytest.fixture
def event(admin, marie, ana):
    """A 3-singer event with the deadline passed: marie and ana are accepted and going."""
    created = create_event(admin)
    for client, _ in (marie, ana):
        response = client.post(
            reverse("karaoke-participation", args=[created["id"]]), {}, format="json"
        )
        assert response.status_code == 201
    return created


# ---------------------------------------------------------------------------
# Event length
# ---------------------------------------------------------------------------


def test_admin_event_without_a_length_is_a_bad_request(admin):
    response = admin.post(
        reverse("karaoke-admin-events"),
        {
            "title": "Karaoke",
            "place": "Chez Marie",
            "starts_at": (timezone.now() + timedelta(days=5)).isoformat(),
            "capacity": 3,
        },
        format="json",
    )
    assert response.status_code == 400


def test_event_body_carries_its_length(event):
    assert event["duration_minutes"] == 180


# ---------------------------------------------------------------------------
# Who can read and who can add
# ---------------------------------------------------------------------------


def test_playlist_needs_a_token(event):
    response = SecureAPIClient().get(playlist_url(event["id"]), secure=True)
    assert response.status_code == 401


def test_going_participant_reads_the_playlist(event, marie, ana):
    add_song(marie[0], event["id"])

    response = ana[0].get(playlist_url(event["id"]))

    assert response.status_code == 200
    assert response.json()["count"] == 1


@pytest.mark.usefixtures("marie")
def test_not_going_person_cannot_read_the_playlist(event, bob):
    client, _ = bob
    response = client.post(reverse("karaoke-participation", args=[event["id"]]), {}, format="json")
    assert response.status_code == 201
    client.patch(
        reverse("karaoke-participation", args=[event["id"]]),
        {"intent": "not_going"},
        format="json",
    )

    response = client.get(playlist_url(event["id"]))

    assert response.status_code == 404


@pytest.mark.usefixtures("marie")
def test_non_participant_cannot_read_the_playlist(event):
    outsider, _ = as_user("outsider")
    assert outsider.get(playlist_url(event["id"])).status_code == 404


def test_waiting_singer_cannot_add_a_song(admin, marie):
    # Deadline still ahead: sign-up is waiting, so no song yet.
    waiting_event = create_event(admin, deadline_in=timedelta(days=5))
    client, _ = marie
    client.post(reverse("karaoke-participation", args=[waiting_event["id"]]), {}, format="json")

    response = add_song(client, waiting_event["id"])

    assert response.status_code == 403


def test_non_participant_cannot_add_a_song(event):
    outsider, _ = as_user("outsider")
    assert add_song(outsider, event["id"]).status_code == 404


# ---------------------------------------------------------------------------
# Adding songs
# ---------------------------------------------------------------------------


def test_adding_a_song_returns_it(event, marie):
    response = add_song(marie[0], event["id"], duration_seconds=213, title="Never Gonna")

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Never Gonna"
    assert body["duration_seconds"] == 213
    assert body["provider"] == "youtube"


def test_a_song_without_a_lookup_or_length_asks_for_one(event, marie):
    # The lookup is stubbed to fail, so the length is needed.
    response = marie[0].post(playlist_url(event["id"]), {"url": OTHER_YOUTUBE}, format="json")

    assert response.status_code == 400
    assert response.json()["code"] == "duration_required"


def test_a_link_that_is_not_a_track_is_refused(event, marie):
    response = add_song(marie[0], event["id"], url="https://example.com/x")
    assert response.status_code == 400


@pytest.mark.parametrize(
    "url", [SPOTIFY, "spotify:track:4uLU6hMCjMI75M1A2tKUQC"], ids=["web-link", "uri"]
)
def test_a_spotify_link_is_refused_as_a_non_youtube_link(event, marie, url):
    response = add_song(marie[0], event["id"], url=url)

    assert response.status_code == 400
    assert "YouTube link" in response.text
    assert "Spotify" not in response.text


def test_the_same_song_again_is_a_conflict_with_the_existing_id(event, marie, ana):
    first = add_song(marie[0], event["id"])
    response = add_song(ana[0], event["id"], url=OTHER_YOUTUBE)

    assert response.status_code == 409
    assert response.json()["song_id"] == first.json()["id"]


def test_the_same_video_in_another_link_form_is_a_conflict(event, marie, ana):
    add_song(marie[0], event["id"], url=YOUTUBE)
    response = add_song(ana[0], event["id"], url="https://youtu.be/dQw4w9WgXcQ")
    assert response.status_code == 409


def test_a_singer_over_their_share_cannot_add_more(admin, marie, ana):
    # Two singers for 60 minutes: a 1800-second share each. Two 1200-second songs take the
    # singer past it, and the third is refused. (Each song is within the 20-minute bound.)
    small = create_event(admin, capacity=2, duration_minutes=60)
    for client, _ in (marie, ana):
        client.post(reverse("karaoke-participation", args=[small["id"]]), {}, format="json")
    marie_client = marie[0]
    assert add_song(marie_client, small["id"], duration_seconds=1200).status_code == 201
    assert (
        add_song(marie_client, small["id"], url=YOUTUBE, duration_seconds=1200).status_code == 201
    )

    response = add_song(
        marie_client, small["id"], url="https://youtu.be/bbbbbbbbbbb", duration_seconds=60
    )

    assert response.status_code == 409


# ---------------------------------------------------------------------------
# Owner-only changes
# ---------------------------------------------------------------------------


def test_owner_changes_their_song(event, marie):
    song_id = add_song(marie[0], event["id"]).json()["id"]
    url = reverse("karaoke-playlist-song", args=[event["id"], song_id])

    response = marie[0].patch(url, {"title": "Renamed"}, format="json")

    assert response.status_code == 200
    assert response.json()["title"] == "Renamed"


def test_another_singer_cannot_change_a_song(event, marie, ana):
    song_id = add_song(marie[0], event["id"]).json()["id"]
    url = reverse("karaoke-playlist-song", args=[event["id"], song_id])

    assert ana[0].patch(url, {"title": "Mine"}, format="json").status_code == 403


def test_owner_deletes_their_song_and_others_cannot(event, marie, ana):
    song_id = add_song(marie[0], event["id"]).json()["id"]
    url = reverse("karaoke-playlist-song", args=[event["id"], song_id])

    assert ana[0].delete(url).status_code == 403
    assert marie[0].delete(url).status_code == 204
    assert SongModel.objects.filter(id=song_id).count() == 0


# ---------------------------------------------------------------------------
# Pagination
# ---------------------------------------------------------------------------


def test_playlist_pages_its_songs(event, marie):
    for n in range(5):
        add_song(marie[0], event["id"], url=f"https://youtu.be/aaaaaaaaaa{n}", duration_seconds=60)

    page = marie[0].get(playlist_url(event["id"]), {"page": 2, "page_size": 2}).json()

    assert page["count"] == 5
    assert page["page"] == 2
    assert page["page_size"] == 2
    assert len(page["results"]) == 2


def test_playlist_page_past_the_end_is_empty(event, marie):
    response = marie[0].get(playlist_url(event["id"]), {"page": 99})
    assert response.status_code == 200
    assert response.json()["results"] == []


@pytest.mark.parametrize("query", [{"page_size": 0}, {"page_size": 51}, {"page": 0}])
def test_playlist_bad_page_arguments_are_refused(event, marie, query):
    assert marie[0].get(playlist_url(event["id"]), query).status_code == 400


def test_playlist_list_has_a_fixed_number_of_queries(event, marie, django_assert_max_num_queries):
    for n in range(10):
        add_song(marie[0], event["id"], url=f"https://youtu.be/aaaaaaaaaa{n}", duration_seconds=30)

    with django_assert_max_num_queries(12):
        response = marie[0].get(playlist_url(event["id"]), {"page_size": 50})

    assert response.status_code == 200
    assert len(response.json()["results"]) == 10


def test_playlist_marks_own_songs(event, marie, ana):
    add_song(marie[0], event["id"])
    results = ana[0].get(playlist_url(event["id"])).json()["results"]
    assert results[0]["is_mine"] is False
    assert results[0]["owner_pseudo"] == "marie"


# ---------------------------------------------------------------------------
# Budget
# ---------------------------------------------------------------------------


def test_budget_shows_the_share_before_songs_are_entered(event, marie):
    response = marie[0].get(reverse("karaoke-playlist-budget", args=[event["id"]]))

    body = response.json()
    assert response.status_code == 200
    assert body["event_seconds"] == 180 * 60
    assert body["singers"] == 2  # marie and ana, accepted and going, past the deadline
    assert body["share_seconds"] == 180 * 60 // 2
    assert body["used_seconds"] == 0


def test_budget_drops_as_songs_are_added(event, marie):
    add_song(marie[0], event["id"], duration_seconds=300)

    body = marie[0].get(reverse("karaoke-playlist-budget", args=[event["id"]])).json()

    assert body["used_seconds"] == 300
    assert body["remaining_share_seconds"] == 180 * 60 // 2 - 300
    assert body["event_remaining_seconds"] == 180 * 60 - 300


# ---------------------------------------------------------------------------
# Duets
# ---------------------------------------------------------------------------


def test_duet_is_requested_and_accepted_by_the_owner(event, marie, ana):
    song_id = add_song(marie[0], event["id"]).json()["id"]
    request_url = reverse("karaoke-duet-requests", args=[event["id"], song_id])

    asked = ana[0].post(request_url)
    assert asked.status_code == 201
    answer_url = reverse("karaoke-duet-request", args=[event["id"], asked.json()["id"]])

    answered = marie[0].patch(answer_url, {"status": "accepted"}, format="json")

    assert answered.status_code == 200
    assert answered.json()["status"] == "accepted"
    results = marie[0].get(playlist_url(event["id"])).json()["results"]
    assert results[0]["co_singers"] == ["ana"]


def test_owner_cannot_duet_their_own_song(event, marie):
    song_id = add_song(marie[0], event["id"]).json()["id"]
    response = marie[0].post(reverse("karaoke-duet-requests", args=[event["id"], song_id]))
    assert response.status_code == 409


def test_asking_for_the_same_duet_twice_is_a_conflict(event, marie, ana):
    song_id = add_song(marie[0], event["id"]).json()["id"]
    url = reverse("karaoke-duet-requests", args=[event["id"], song_id])
    ana[0].post(url)
    assert ana[0].post(url).status_code == 409


def test_only_the_owner_answers_a_duet(event, marie, ana):
    song_id = add_song(marie[0], event["id"]).json()["id"]
    asked = ana[0].post(reverse("karaoke-duet-requests", args=[event["id"], song_id]))
    answer_url = reverse("karaoke-duet-request", args=[event["id"], asked.json()["id"]])

    assert ana[0].patch(answer_url, {"status": "accepted"}, format="json").status_code == 403


def test_duet_answer_must_be_accepted_or_declined(event, marie, ana):
    song_id = add_song(marie[0], event["id"]).json()["id"]
    asked = ana[0].post(reverse("karaoke-duet-requests", args=[event["id"], song_id]))
    answer_url = reverse("karaoke-duet-request", args=[event["id"], asked.json()["id"]])

    assert marie[0].patch(answer_url, {"status": "pending"}, format="json").status_code == 400


# ---------------------------------------------------------------------------
# Leaving the night and deleting the event
# ---------------------------------------------------------------------------


def test_stopping_going_removes_the_songs_and_duets_of_that_person(event, marie, ana):
    song_id = add_song(marie[0], event["id"]).json()["id"]
    ana[0].post(reverse("karaoke-duet-requests", args=[event["id"], song_id]))

    response = marie[0].patch(
        reverse("karaoke-participation", args=[event["id"]]),
        {"intent": "not_going"},
        format="json",
    )

    assert response.status_code == 200
    assert not SongModel.objects.filter(id=song_id).exists()
    assert not DuetRequestModel.objects.exists()
    assert ana[0].get(playlist_url(event["id"])).json()["count"] == 0


def test_deleting_an_event_removes_its_playlist(event, marie, admin):
    song_id = add_song(marie[0], event["id"]).json()["id"]

    response = admin.delete(reverse("karaoke-admin-event", args=[event["id"]]))

    assert response.status_code == 204
    assert not SongModel.objects.filter(id=song_id).exists()
    assert not EventModel.objects.filter(id=event["id"]).exists()


def test_a_closed_event_refuses_songs(admin, marie):
    closed = create_event(admin, starts_in=timedelta(hours=-1), deadline_in=timedelta(days=-3))
    client, _ = marie
    assert add_song(client, closed["id"]).status_code == 404


def test_admin_refusing_a_singer_removes_their_songs(event, marie, admin):
    song_id = add_song(marie[0], event["id"]).json()["id"]
    marie_id = marie[1]

    response = admin.patch(
        reverse("karaoke-admin-placement", args=[event["id"], marie_id]),
        {"placement": "refused"},
        format="json",
    )

    assert response.status_code == 200
    assert not SongModel.objects.filter(id=song_id).exists()


def test_banning_a_singer_removes_their_songs(event, marie, admin):
    song_id = add_song(marie[0], event["id"]).json()["id"]
    marie_id = marie[1]

    response = admin.post(
        reverse("karaoke-admin-bans", args=[marie_id]),
        {"event_id": event["id"]},
        format="json",
    )

    assert response.status_code == 201
    assert not SongModel.objects.filter(id=song_id).exists()
