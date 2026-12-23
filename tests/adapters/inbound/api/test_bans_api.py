import uuid
from datetime import timedelta

import pytest
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from adapters.outbound.db.karaoke.repositories.participant_repository_impl import (
    ParticipantRepositoryImpl,
)
from tests.fakes.builders.api_builders import verify

pytestmark = pytest.mark.django_db

PASSWORD = "Karaoke-night-1"


class SecureAPIClient(APIClient):
    def generic(self, method, path, data="", content_type="application/octet-stream", **extra):
        extra.setdefault("secure", True)
        return super().generic(method, path, data, content_type, **extra)


def sign_up(pseudo: str) -> dict:
    response = SecureAPIClient().post(
        reverse("auth-sign-up"),
        {"fullname": f"{pseudo.title()} Curie", "pseudo": pseudo, "password": PASSWORD},
        format="json",
    )
    assert response.status_code == 201
    body = response.json()
    verify(body["participant_id"])
    return body


def as_user(tokens: dict) -> SecureAPIClient:
    client = SecureAPIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access_token']}")
    return client


@pytest.fixture
def admin():
    body = sign_up("admin")
    ParticipantRepositoryImpl().grant_staff("admin")
    return as_user(body)


@pytest.fixture
def marie():
    body = sign_up("marie")
    return as_user(body), body["participant_id"]


def create_event(admin_client, *, starts_in=timedelta(days=10), capacity=5) -> dict:
    starts_at = timezone.now() + starts_in
    response = admin_client.post(
        reverse("karaoke-admin-events"),
        {
            "title": "Karaoke",
            "place": "Chez Marie",
            "starts_at": starts_at.isoformat(),
            "capacity": capacity,
            "duration_minutes": 180,
        },
        format="json",
    )
    assert response.status_code == 201, response.content
    return response.json()


def ban_url(participant_id) -> str:
    return reverse("karaoke-admin-bans", args=[participant_id])


# delete an event


def test_admin_deletes_an_event_before_it_starts(admin):
    event = create_event(admin)

    response = admin.delete(reverse("karaoke-admin-event", args=[event["id"]]))

    assert response.status_code == 204
    assert admin.get(reverse("karaoke-admin-events")).json() == []


def test_admin_cannot_delete_an_event_that_has_started(admin):
    event = create_event(admin, starts_in=timedelta(days=-1))

    response = admin.delete(reverse("karaoke-admin-event", args=[event["id"]]))

    assert response.status_code == 409


def test_non_admin_gets_404_when_deleting_an_event(admin, marie):
    client, _ = marie
    event = create_event(admin)

    response = client.delete(reverse("karaoke-admin-event", args=[event["id"]]))

    assert response.status_code == 404


# global ban


def test_global_ban_stops_sign_in_with_the_wrong_password_answer(admin, marie):
    _, marie_id = marie
    assert admin.post(ban_url(marie_id), {}, format="json").status_code == 201

    response = SecureAPIClient().post(
        reverse("auth-sign-in"), {"pseudo": "marie", "password": PASSWORD}, format="json"
    )

    assert response.status_code == 401


def test_global_ban_stops_an_access_token_issued_before_the_ban(admin, marie):
    client, marie_id = marie
    create_event(admin)
    assert client.get(reverse("karaoke-events")).status_code == 200

    admin.post(ban_url(marie_id), {}, format="json")

    assert client.get(reverse("karaoke-events")).status_code == 401


def test_admin_lifts_a_global_ban(admin, marie):
    _, marie_id = marie
    admin.post(ban_url(marie_id), {}, format="json")

    response = admin.delete(ban_url(marie_id))

    assert response.status_code == 204
    sign_in = SecureAPIClient().post(
        reverse("auth-sign-in"), {"pseudo": "marie", "password": PASSWORD}, format="json"
    )
    assert sign_in.status_code == 200


def test_unbanning_someone_who_is_not_banned_is_not_found(admin, marie):
    _, marie_id = marie

    assert admin.delete(ban_url(marie_id)).status_code == 404


# per-event ban


def test_per_event_ban_refuses_signing_up_to_that_event(admin, marie):
    client, marie_id = marie
    event = create_event(admin)
    admin.post(ban_url(marie_id), {"event_id": event["id"]}, format="json")

    response = client.post(
        reverse("karaoke-participation", args=[event["id"]]), {"invites": 0}, format="json"
    )

    assert response.status_code == 403


def test_per_event_ban_leaves_other_events_open(admin, marie):
    client, marie_id = marie
    banned_from = create_event(admin)
    other = create_event(admin, starts_in=timedelta(days=20))
    admin.post(ban_url(marie_id), {"event_id": banned_from["id"]}, format="json")

    response = client.post(
        reverse("karaoke-participation", args=[other["id"]]), {"invites": 0}, format="json"
    )

    assert response.status_code == 201


def test_per_event_ban_lifted_by_unban_with_event_id_allows_signing_up_again(admin, marie):
    client, marie_id = marie
    event = create_event(admin)
    admin.post(ban_url(marie_id), {"event_id": event["id"]}, format="json")

    admin.delete(f"{ban_url(marie_id)}?event_id={event['id']}")
    response = client.post(
        reverse("karaoke-participation", args=[event["id"]]), {"invites": 0}, format="json"
    )

    assert response.status_code == 201


def test_non_admin_gets_404_on_the_ban_routes(marie):
    client, marie_id = marie

    assert client.post(ban_url(marie_id), {}, format="json").status_code == 404
    assert client.delete(ban_url(marie_id)).status_code == 404


def test_anonymous_visitor_gets_404_on_the_ban_routes():
    assert SecureAPIClient().post(ban_url(uuid.uuid4()), {}, format="json").status_code == 404
