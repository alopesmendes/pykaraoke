import uuid
from datetime import timedelta
from zoneinfo import ZoneInfo

import pytest
from django.urls import reverse
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from rest_framework.test import APIClient

from adapters.outbound.db.karaoke.repositories.event_repository_impl import EventRepositoryImpl
from domain.karaoke.entities.event_entity import Event
from domain.karaoke.rules.event_rules import next_event_start
from tests.fakes.builders.api_builders import promote_to_admin, verify

pytestmark = pytest.mark.django_db

PASSWORD = "Karaoke-night-1"


class SecureAPIClient(APIClient):
    """Production redirects plain HTTP to HTTPS, so the tests talk HTTPS by default."""

    def generic(self, method, path, data="", content_type="application/octet-stream", **extra):
        extra.setdefault("secure", True)
        return super().generic(method, path, data, content_type, **extra)


def sign_up(client, pseudo: str) -> dict:
    response = client.post(
        reverse("auth-sign-up"),
        {"fullname": f"{pseudo.title()} Curie", "pseudo": pseudo, "password": PASSWORD},
        format="json",
        secure=True,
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
    client = SecureAPIClient()
    body = sign_up(client, "admin")
    body.update(promote_to_admin("admin", PASSWORD))
    return as_user(body), body["participant_id"]


@pytest.fixture
def marie():
    body = sign_up(SecureAPIClient(), "marie")
    return as_user(body), body["participant_id"]


@pytest.fixture
def ana():
    body = sign_up(SecureAPIClient(), "ana")
    return as_user(body), body["participant_id"]


def create_event(admin_client, *, starts_in=timedelta(days=10), deadline_in=None, capacity=5):
    now = timezone.now()
    payload = {
        "title": "Karaoke du soir",
        "place": "Chez Marie",
        "starts_at": (now + starts_in).isoformat(),
        "capacity": capacity,
        "duration_minutes": 180,
    }
    if deadline_in is not None:
        payload["signup_deadline"] = (now + deadline_in).isoformat()
    response = admin_client.post(reverse("karaoke-admin-events"), payload, format="json")
    assert response.status_code == 201, response.content
    return response.json()


# admin: create and list events


def test_admin_creates_an_event(admin):
    client, _ = admin

    body = create_event(client)

    assert body["title"] == "Karaoke du soir"
    assert body["place"] == "Chez Marie"
    assert body["capacity"] == 5
    assert body["signup_deadline"] is not None


def test_admin_event_list_keeps_closed_events_with_a_flag(admin):
    client, _ = admin
    create_event(client, starts_in=timedelta(days=10))
    EventRepositoryImpl().add(
        Event(
            id=uuid.uuid4(),
            title="Ancien",
            place="Chez Paul",
            starts_at=timezone.now() - timedelta(days=3),
            capacity=5,
            signup_deadline=timezone.now() - timedelta(days=4),
        )
    )

    rows = client.get(reverse("karaoke-admin-events")).json()

    assert sorted(row["is_closed"] for row in rows) == [False, True]


def test_event_with_zero_capacity_is_a_bad_request(admin):
    client, _ = admin

    response = client.post(
        reverse("karaoke-admin-events"),
        {
            "title": "Karaoke",
            "place": "Chez Marie",
            "starts_at": (timezone.now() + timedelta(days=5)).isoformat(),
            "capacity": 0,
            "duration_minutes": 180,
        },
        format="json",
    )

    assert response.status_code == 400


def test_event_longer_than_six_hours_is_a_bad_request(admin):
    client, _ = admin

    response = client.post(
        reverse("karaoke-admin-events"),
        {
            "title": "Karaoke",
            "place": "Chez Marie",
            "starts_at": (timezone.now() + timedelta(days=5)).isoformat(),
            "capacity": 5,
            "duration_minutes": 361,
        },
        format="json",
    )

    assert response.status_code == 400


def test_event_at_exactly_six_hours_is_created(admin):
    client, _ = admin

    response = client.post(
        reverse("karaoke-admin-events"),
        {"duration_minutes": 360},
        format="json",
    )

    assert response.status_code == 201
    assert response.json()["duration_minutes"] == 360


def test_admin_creates_an_event_with_an_empty_body_and_gets_every_default(admin):
    client, _ = admin

    response = client.post(reverse("karaoke-admin-events"), {}, format="json")

    assert response.status_code == 201
    body = response.json()
    assert body["title"] == "Karaoke"
    assert body["place"] == "https://maps.app.goo.gl/fWY4x1zcAJsrZrFH6"
    assert body["capacity"] == 12
    assert body["duration_minutes"] == 180
    starts_at = parse_datetime(body["starts_at"]).astimezone(ZoneInfo("Europe/Paris"))
    assert (starts_at.weekday(), starts_at.hour, starts_at.minute) == (5, 18, 0)
    assert starts_at > timezone.now()


def test_admin_creates_an_event_with_only_a_deadline(admin):
    client, _ = admin
    # The deadline must fall before the default start, which is the next Saturday at 18h00 in Paris.
    deadline = next_event_start(timezone.now()) - timedelta(hours=1)

    response = client.post(
        reverse("karaoke-admin-events"), {"signup_deadline": deadline.isoformat()}, format="json"
    )

    assert response.status_code == 201
    assert parse_datetime(response.json()["signup_deadline"]) == deadline


def test_the_deadline_still_defaults_to_the_day_before_the_start(admin):
    client, _ = admin

    body = client.post(reverse("karaoke-admin-events"), {}, format="json").json()

    assert parse_datetime(body["signup_deadline"]) == parse_datetime(body["starts_at"]) - timedelta(
        days=1
    )


def test_sent_values_replace_the_defaults(admin):
    client, _ = admin

    body = create_event(client, capacity=7)

    assert (body["title"], body["place"], body["capacity"]) == ("Karaoke du soir", "Chez Marie", 7)
    assert body["duration_minutes"] == 180


@pytest.mark.parametrize(
    "payload",
    [{"capacity": 0}, {"capacity": 21}, {"duration_minutes": 0}, {"duration_minutes": 361}],
)
def test_invalid_sent_values_are_refused_not_defaulted(admin, payload):
    client, _ = admin

    response = client.post(reverse("karaoke-admin-events"), payload, format="json")

    assert response.status_code == 400


def test_event_capacity_accepts_exactly_twenty(admin):
    client, _ = admin

    response = client.post(reverse("karaoke-admin-events"), {"capacity": 20}, format="json")

    assert response.status_code == 201


def capacity_url(event_id) -> str:
    return reverse("karaoke-admin-event", args=[event_id])


def test_admin_changes_the_capacity_of_an_event(admin):
    client, _ = admin
    event = create_event(client, capacity=5)

    response = client.patch(capacity_url(event["id"]), {"capacity": 8}, format="json")

    assert response.status_code == 200
    assert response.json()["capacity"] == 8
    assert client.get(reverse("karaoke-admin-events")).json()[0]["capacity"] == 8


def test_patch_event_capacity_returns_401_when_not_admin(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    event = create_event(admin_client, capacity=5)

    response = client.patch(capacity_url(event["id"]), {"capacity": 8}, format="json")

    assert response.status_code == 401


def test_patch_event_capacity_returns_404_when_event_is_unknown(admin):
    client, _ = admin

    response = client.patch(capacity_url(uuid.uuid4()), {"capacity": 8}, format="json")

    assert response.status_code == 404


def test_patch_event_capacity_returns_404_for_an_anonymous_visitor():
    response = SecureAPIClient().patch(capacity_url(uuid.uuid4()), {"capacity": 8}, format="json")

    assert response.status_code == 404


def test_patch_event_capacity_returns_409_with_its_own_code_when_the_event_has_started(admin):
    client, _ = admin
    started = Event(
        id=uuid.uuid4(),
        title="Passé",
        place="Chez Paul",
        starts_at=timezone.now() - timedelta(days=3),
        capacity=5,
        signup_deadline=timezone.now() - timedelta(days=4),
    )
    EventRepositoryImpl().add(started)

    response = client.patch(capacity_url(started.id), {"capacity": 8}, format="json")

    assert response.status_code == 409
    assert response.json()["code"] == "event_started"
    assert EventRepositoryImpl().get(started.id).capacity == 5


def test_patch_event_capacity_returns_409_when_below_seats_taken(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    event = create_event(admin_client, deadline_in=timedelta(hours=-1), capacity=5)
    client.post(reverse("karaoke-participation", args=[event["id"]]), {"invites": 2}, format="json")

    response = admin_client.patch(capacity_url(event["id"]), {"capacity": 2}, format="json")

    assert response.status_code == 409
    assert admin_client.get(reverse("karaoke-admin-events")).json()[0]["capacity"] == 5


def test_non_admin_gets_401_on_admin_routes(marie):
    client, _ = marie

    assert client.get(reverse("karaoke-admin-events")).status_code == 401


def test_anonymous_visitor_gets_404_on_admin_routes():
    assert SecureAPIClient().get(reverse("karaoke-admin-events")).status_code == 404


# participant: see events and their own placement


def test_participant_sees_only_open_events(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    open_event = create_event(admin_client, starts_in=timedelta(days=10))
    EventRepositoryImpl().add(
        Event(
            id=uuid.uuid4(),
            title="Ancien",
            place="Chez Paul",
            starts_at=timezone.now() - timedelta(days=3),
            capacity=5,
            signup_deadline=timezone.now() - timedelta(days=4),
        )
    )

    rows = client.get(reverse("karaoke-events")).json()

    assert [row["id"] for row in rows] == [open_event["id"]]


@pytest.mark.usefixtures("admin")
def test_a_closed_event_answers_404_to_a_participant(marie):
    client, _ = marie
    closed_id = uuid.uuid4()
    EventRepositoryImpl().add(
        Event(
            id=closed_id,
            title="Ancien",
            place="Chez Paul",
            starts_at=timezone.now() - timedelta(days=3),
            capacity=5,
            signup_deadline=timezone.now() - timedelta(days=4),
        )
    )

    detail = client.get(reverse("karaoke-event", args=[closed_id]))
    signing = client.post(
        reverse("karaoke-participation", args=[closed_id]), {"invites": 0}, format="json"
    )

    assert detail.status_code == 404
    assert signing.status_code == 404


def test_anonymous_participant_gets_401_on_participant_routes(admin):
    admin_client, _ = admin
    event = create_event(admin_client)

    response = SecureAPIClient().get(reverse("karaoke-event", args=[event["id"]]))

    assert response.status_code == 401


# participant: sign up, invite, change


def test_sign_up_before_the_deadline_is_waiting(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    event = create_event(admin_client, deadline_in=timedelta(days=5))

    response = client.post(
        reverse("karaoke-participation", args=[event["id"]]), {"invites": 2}, format="json"
    )

    assert response.status_code == 201
    assert response.json()["placement"] == "waiting"
    assert response.json()["invites"] == 2


def test_sign_up_after_the_deadline_takes_a_place_when_it_fits(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    event = create_event(admin_client, deadline_in=timedelta(hours=-1), capacity=3)

    response = client.post(
        reverse("karaoke-participation", args=[event["id"]]), {"invites": 1}, format="json"
    )

    assert response.json()["placement"] == "accepted"


def test_signing_up_twice_is_a_conflict(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    event = create_event(admin_client)
    url = reverse("karaoke-participation", args=[event["id"]])
    client.post(url, {"invites": 0}, format="json")

    assert client.post(url, {"invites": 0}, format="json").status_code == 409


def test_participant_reads_their_own_placement(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    event = create_event(admin_client)
    url = reverse("karaoke-participation", args=[event["id"]])
    client.post(url, {"invites": 0}, format="json")

    response = client.get(url)

    assert response.status_code == 200
    assert response.json()["placement"] == "waiting"
    assert response.json()["place"] == "Chez Marie"
    assert response.json()["starts_at"] == event["starts_at"]


def test_reading_own_placement_without_signing_up_is_not_found(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    event = create_event(admin_client)

    response = client.get(reverse("karaoke-participation", args=[event["id"]]))

    assert response.status_code == 404


def test_participant_changes_intent_to_not_going(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    event = create_event(admin_client)
    url = reverse("karaoke-participation", args=[event["id"]])
    client.post(url, {"invites": 0}, format="json")

    response = client.patch(url, {"intent": "not_going"}, format="json")

    assert response.status_code == 200
    assert response.json()["intent"] == "not_going"


def test_invite_change_over_capacity_is_a_conflict(admin, marie, ana):
    admin_client, _ = admin
    client, _ = marie
    other, _ = ana
    event = create_event(admin_client, deadline_in=timedelta(hours=-1), capacity=3)
    url = reverse("karaoke-participation", args=[event["id"]])
    client.post(url, {"invites": 0}, format="json")
    other.post(url, {"invites": 0}, format="json")

    response = client.patch(url, {"invites": 2}, format="json")

    assert response.status_code == 409
    assert client.get(url).json()["invites"] == 0


def test_negative_invites_are_a_bad_request(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    event = create_event(admin_client)
    url = reverse("karaoke-participation", args=[event["id"]])
    client.post(url, {"invites": 0}, format="json")

    assert client.patch(url, {"invites": -1}, format="json").status_code == 400


def test_four_invites_are_a_bad_request_at_sign_up_and_on_change(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    event = create_event(admin_client)
    url = reverse("karaoke-participation", args=[event["id"]])

    assert client.post(url, {"invites": 4}, format="json").status_code == 400
    assert client.post(url, {"invites": 3}, format="json").status_code == 201
    assert client.patch(url, {"invites": 4}, format="json").status_code == 400
    assert client.get(url).json()["invites"] == 3


# admin: roster, placement override, history


def test_admin_roster_shows_invites_and_headcount(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    event = create_event(admin_client, deadline_in=timedelta(hours=-1), capacity=5)
    client.post(reverse("karaoke-participation", args=[event["id"]]), {"invites": 2}, format="json")

    body = admin_client.get(reverse("karaoke-admin-roster", args=[event["id"]])).json()

    assert body["capacity"] == 5
    assert body["seats_taken"] == 3
    assert [(row["pseudo"], row["invites"]) for row in body["rows"]] == [("marie", 2)]


def test_admin_overrides_a_placement(admin, marie):
    admin_client, admin_id = admin
    client, marie_id = marie
    event = create_event(admin_client)
    client.post(reverse("karaoke-participation", args=[event["id"]]), {"invites": 0}, format="json")

    response = admin_client.patch(
        reverse("karaoke-admin-placement", args=[event["id"], marie_id]),
        {"placement": "refused"},
        format="json",
    )

    assert response.status_code == 200
    assert response.json()["placement"] == "refused"


def test_admin_placement_rejects_an_unknown_value(admin, marie):
    admin_client, _ = admin
    client, marie_id = marie
    event = create_event(admin_client)
    client.post(reverse("karaoke-participation", args=[event["id"]]), {"invites": 0}, format="json")

    response = admin_client.patch(
        reverse("karaoke-admin-placement", args=[event["id"], marie_id]),
        {"placement": "maybe"},
        format="json",
    )

    assert response.status_code == 400


def test_admin_history_lists_each_event_of_a_participant(admin, marie):
    admin_client, _ = admin
    client, marie_id = marie
    event = create_event(admin_client)
    client.post(reverse("karaoke-participation", args=[event["id"]]), {"invites": 1}, format="json")

    rows = admin_client.get(reverse("karaoke-admin-history", args=[marie_id])).json()

    assert [(row["title"], row["invites"]) for row in rows] == [("Karaoke du soir", 1)]


@pytest.mark.usefixtures("admin")
def test_admin_route_with_a_bad_token_answers_404_not_401():
    response = SecureAPIClient(HTTP_AUTHORIZATION="Bearer not-a-real-token").get(
        reverse("karaoke-admin-events")
    )

    assert response.status_code == 404


def test_participant_route_with_a_bad_token_answers_401(admin):
    admin_client, _ = admin
    event = create_event(admin_client)

    response = SecureAPIClient(HTTP_AUTHORIZATION="Bearer not-a-real-token").get(
        reverse("karaoke-event", args=[event["id"]])
    )

    assert response.status_code == 401


def test_participant_gets_401_on_the_admin_roster(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    event = create_event(admin_client)

    response = client.get(reverse("karaoke-admin-roster", args=[event["id"]]))

    assert response.status_code == 401


def test_participant_sees_the_seats_taken_in_the_list_and_the_detail(admin, marie):
    admin_client, _ = admin
    client, _ = marie
    event = create_event(admin_client, deadline_in=timedelta(hours=-1), capacity=5)
    client.post(reverse("karaoke-participation", args=[event["id"]]), {"invites": 2}, format="json")

    [row] = client.get(reverse("karaoke-events")).json()
    detail = client.get(reverse("karaoke-event", args=[event["id"]])).json()

    assert (row["seats_taken"], detail["seats_taken"]) == (3, 3)
