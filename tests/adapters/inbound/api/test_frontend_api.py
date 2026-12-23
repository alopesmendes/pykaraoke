"""Routes the frontend needs: who am I, my events, duet requests on my songs, refresh.

Also the seat count on the admin event list. Each route is checked for the visitor (401), the
non-staff caller where the route is an admin one (404), and the owner or participant.
"""

from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from adapters.outbound.db.karaoke.models.event_model import EventModel
from adapters.outbound.db.karaoke.repositories.participant_repository_impl import (
    ParticipantRepositoryImpl,
)
from tests.fakes.builders.api_builders import verify

pytestmark = pytest.mark.django_db

PASSWORD = "Karaoke-night-1"


class SecureAPIClient(APIClient):
    """Production redirects plain HTTP to HTTPS, so the tests talk HTTPS by default."""

    def generic(self, method, path, data="", content_type="application/octet-stream", **extra):
        extra.setdefault("secure", True)
        return super().generic(method, path, data, content_type, **extra)


def sign_up(pseudo: str) -> dict:
    response = SecureAPIClient().post(
        reverse("auth-sign-up"),
        {"fullname": f"{pseudo.title()} Curie", "pseudo": pseudo, "password": PASSWORD},
        format="json",
        secure=True,
    )
    assert response.status_code == 201
    body = response.json()
    verify(body["participant_id"])
    return body


def as_user(body: dict) -> SecureAPIClient:
    client = SecureAPIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {body['access_token']}")
    return client


@pytest.fixture
def admin():
    body = sign_up("admin")
    ParticipantRepositoryImpl().grant_staff("admin")
    return as_user(body), body["participant_id"]


@pytest.fixture
def marie():
    body = sign_up("marie")
    return as_user(body), body["participant_id"]


@pytest.fixture
def ana():
    body = sign_up("ana")
    return as_user(body), body["participant_id"]


def create_event(admin_client, *, capacity=3, deadline_in=timedelta(hours=-1)):
    """Deadline already passed, so a sign-up is accepted straight away while seats are left."""
    now = timezone.now()
    response = admin_client.post(
        reverse("karaoke-admin-events"),
        {
            "title": "Karaoke du soir",
            "place": "Chez Marie",
            "starts_at": (now + timedelta(days=10)).isoformat(),
            "capacity": capacity,
            "duration_minutes": 180,
            "signup_deadline": (now + deadline_in).isoformat(),
        },
        format="json",
    )
    assert response.status_code == 201, response.content
    return response.json()


def sign_up_to(client, event_id):
    response = client.post(reverse("karaoke-participation", args=[event_id]), {}, format="json")
    assert response.status_code == 201, response.content
    return response.json()


def add_song(client, event_id, *, url, duration_seconds=200):
    return client.post(
        reverse("karaoke-playlist", args=[event_id]),
        {"url": url, "duration_seconds": duration_seconds},
        format="json",
    )


YOUTUBE = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


# ---------------------------------------------------------------------------
# GET /api/me/
# ---------------------------------------------------------------------------


def test_me_answers_401_to_a_visitor() -> None:
    response = SecureAPIClient().get(reverse("karaoke-me"))

    assert response.status_code == 401


def test_me_gives_the_name_the_staff_flag_and_the_verification_of_a_participant(marie) -> None:
    client, _ = marie

    response = client.get(reverse("karaoke-me"))

    assert response.status_code == 200
    assert response.json() == {
        "pseudo": "marie",
        "fullname": "Marie Curie",
        "is_staff": False,
        "is_verified": True,
    }


def test_me_says_a_staff_user_is_staff(admin) -> None:
    client, _ = admin

    response = client.get(reverse("karaoke-me"))

    assert response.json()["is_staff"] is True


def test_me_is_not_cached(marie) -> None:
    client, _ = marie

    response = client.get(reverse("karaoke-me"))

    assert response["Cache-Control"] == "no-store"


# ---------------------------------------------------------------------------
# GET /api/me/participations/
# ---------------------------------------------------------------------------


def test_participations_answers_401_to_a_visitor() -> None:
    response = SecureAPIClient().get(reverse("karaoke-me-participations"))

    assert response.status_code == 401


@pytest.mark.usefixtures("ana")
def test_participations_lists_only_the_callers_own_rows(admin, marie) -> None:
    event = create_event(admin[0])
    sign_up_to(marie[0], event["id"])

    response = marie[0].get(reverse("karaoke-me-participations"))

    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 1
    assert rows[0]["id"] == event["id"]
    assert rows[0]["title"] == "Karaoke du soir"
    assert rows[0]["place"] == "Chez Marie"
    assert rows[0]["starts_at"] == event["starts_at"]
    assert rows[0]["placement"] == "accepted"
    assert rows[0]["intent"] == "going"


def test_participations_is_empty_for_someone_with_no_sign_up(marie) -> None:
    response = marie[0].get(reverse("karaoke-me-participations"))

    assert response.status_code == 200
    assert response.json() == []


# ---------------------------------------------------------------------------
# GET /api/events/<id>/playlist/duet-requests/
# ---------------------------------------------------------------------------


def ask_duet(client, event_id, song_id):
    response = client.post(
        reverse("karaoke-duet-requests", args=[event_id, song_id]), {}, format="json"
    )
    assert response.status_code == 201, response.content
    return response.json()


def test_duet_inbox_answers_401_to_a_visitor(admin) -> None:
    event = create_event(admin[0])

    response = SecureAPIClient().get(reverse("karaoke-duet-inbox", args=[event["id"]]))

    assert response.status_code == 401


def test_duet_inbox_lists_the_pending_requests_on_my_songs(admin, marie, ana) -> None:
    event = create_event(admin[0])
    sign_up_to(marie[0], event["id"])
    sign_up_to(ana[0], event["id"])
    song = add_song(marie[0], event["id"], url=YOUTUBE).json()
    duet = ask_duet(ana[0], event["id"], song["id"])

    response = marie[0].get(reverse("karaoke-duet-inbox", args=[event["id"]]))

    assert response.status_code == 200
    rows = response.json()
    assert len(rows) == 1
    assert rows[0]["id"] == duet["id"]
    assert rows[0]["song_id"] == song["id"]
    assert rows[0]["requester_pseudo"] == "ana"
    assert rows[0]["status"] == "pending"


def test_duet_inbox_leaves_out_requests_already_answered(admin, marie, ana) -> None:
    event = create_event(admin[0])
    sign_up_to(marie[0], event["id"])
    sign_up_to(ana[0], event["id"])
    song = add_song(marie[0], event["id"], url=YOUTUBE).json()
    duet = ask_duet(ana[0], event["id"], song["id"])
    marie[0].patch(
        reverse("karaoke-duet-request", args=[event["id"], duet["id"]]),
        {"status": "accepted"},
        format="json",
    )

    response = marie[0].get(reverse("karaoke-duet-inbox", args=[event["id"]]))

    assert response.json() == []


def test_duet_inbox_is_refused_to_a_participant_with_no_songs(admin, marie, ana) -> None:
    event = create_event(admin[0])
    sign_up_to(marie[0], event["id"])
    sign_up_to(ana[0], event["id"])
    add_song(marie[0], event["id"], url=YOUTUBE)

    response = ana[0].get(reverse("karaoke-duet-inbox", args=[event["id"]]))

    assert response.status_code == 403


def test_duet_inbox_is_404_for_a_closed_event(admin, marie, ana) -> None:
    event = create_event(admin[0])
    sign_up_to(marie[0], event["id"])
    sign_up_to(ana[0], event["id"])
    song = add_song(marie[0], event["id"], url=YOUTUBE).json()
    ask_duet(ana[0], event["id"], song["id"])
    started = timezone.now() - timedelta(days=2)
    EventModel.objects.filter(id=event["id"]).update(starts_at=started, signup_deadline=started)

    response = marie[0].get(reverse("karaoke-duet-inbox", args=[event["id"]]))

    assert response.status_code == 404


# ---------------------------------------------------------------------------
# POST /api/token/refresh/
# ---------------------------------------------------------------------------


def test_refresh_gives_a_new_pair_and_refuses_the_old_refresh_token() -> None:
    body = sign_up("ines")
    old_refresh = body["refresh_token"]

    first = SecureAPIClient().post(
        reverse("karaoke-token-refresh"), {"refresh": old_refresh}, format="json"
    )
    second = SecureAPIClient().post(
        reverse("karaoke-token-refresh"), {"refresh": old_refresh}, format="json"
    )

    assert first.status_code == 200
    assert first.json()["refresh"] != old_refresh
    assert "access" in first.json()
    assert second.status_code == 401


def test_refresh_refuses_a_garbage_token() -> None:
    response = SecureAPIClient().post(
        reverse("karaoke-token-refresh"), {"refresh": "not-a-token"}, format="json"
    )

    assert response.status_code == 401


# ---------------------------------------------------------------------------
# GET /api/admin/events/ carries seats_taken
# ---------------------------------------------------------------------------


def test_admin_event_list_carries_the_seats_taken_for_each_event(admin, marie, ana) -> None:
    event = create_event(admin[0], capacity=5)
    sign_up_to(marie[0], event["id"])
    sign_up_to(ana[0], event["id"])
    marie[0].patch(
        reverse("karaoke-participation", args=[event["id"]]), {"invites": 2}, format="json"
    )

    rows = admin[0].get(reverse("karaoke-admin-events")).json()
    roster = admin[0].get(reverse("karaoke-admin-roster", args=[event["id"]])).json()

    row = next(r for r in rows if r["id"] == event["id"])
    # Marie with 2 guests takes 3 seats, Ana takes 1.
    assert row["seats_taken"] == roster["seats_taken"] == 4


def test_admin_event_list_is_still_404_for_a_participant(marie) -> None:
    response = marie[0].get(reverse("karaoke-admin-events"))

    assert response.status_code == 404


# ---------------------------------------------------------------------------
# CORS: the frontend runs on another origin and sends a Bearer token
# ---------------------------------------------------------------------------


def test_an_allowed_origin_gets_the_cors_header(marie, settings) -> None:
    settings.CORS_ALLOWED_ORIGINS = ["http://localhost:5500"]

    response = marie[0].get(reverse("karaoke-me"), HTTP_ORIGIN="http://localhost:5500")

    assert response["Access-Control-Allow-Origin"] == "http://localhost:5500"


def test_an_other_origin_gets_no_cors_header(marie, settings) -> None:
    settings.CORS_ALLOWED_ORIGINS = ["http://localhost:5500"]

    response = marie[0].get(reverse("karaoke-me"), HTTP_ORIGIN="https://evil.example.com")

    assert "Access-Control-Allow-Origin" not in response


def test_preflight_allows_the_authorization_header(settings) -> None:
    settings.CORS_ALLOWED_ORIGINS = ["http://localhost:5500"]

    response = SecureAPIClient().options(
        reverse("karaoke-me"),
        HTTP_ORIGIN="http://localhost:5500",
        HTTP_ACCESS_CONTROL_REQUEST_METHOD="GET",
        HTTP_ACCESS_CONTROL_REQUEST_HEADERS="authorization",
    )

    assert response.status_code == 200
    assert "authorization" in response["Access-Control-Allow-Headers"].lower()
