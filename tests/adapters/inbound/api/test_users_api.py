import uuid
from datetime import timedelta

import pytest
from django.db import connection
from django.test.utils import CaptureQueriesContext
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from tests.fakes.builders.api_builders import promote_to_admin, verify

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


def make_admin(pseudo: str) -> tuple[SecureAPIClient, str]:
    body = sign_up(pseudo)
    body.update(promote_to_admin(pseudo, PASSWORD))
    return as_user(body), body["participant_id"]


@pytest.fixture
def admin():
    return make_admin("admin")[0]


@pytest.fixture
def admin_and_id():
    return make_admin("admin")


@pytest.fixture
def marie():
    body = sign_up("marie")
    return as_user(body), body["participant_id"]


def create_event(admin_client, *, starts_in=timedelta(days=10)) -> dict:
    response = admin_client.post(
        reverse("karaoke-admin-events"),
        {
            "title": "Karaoke",
            "place": "Chez Marie",
            "starts_at": (timezone.now() + starts_in).isoformat(),
            "capacity": 5,
            "duration_minutes": 180,
        },
        format="json",
    )
    assert response.status_code == 201, response.content
    return response.json()


def join(client, event, *, placement: str, admin_client, participant_id) -> None:
    """Sign up, then let the admin put the person in the given placement."""
    url = reverse("karaoke-participation", args=[event["id"]])
    assert client.post(url, {"invites": 0}, format="json").status_code == 201
    override = admin_client.patch(
        reverse("karaoke-admin-placement", args=[event["id"], participant_id]),
        {"placement": placement},
        format="json",
    )
    assert override.status_code == 200


def users(client, **params):
    return client.get(reverse("karaoke-admin-users"), params)


def pseudos(response) -> list[str]:
    return sorted(row["pseudo"] for row in response.json()["results"])


# the list


def test_admin_reads_a_page_of_users_with_the_dashboard_fields(admin, marie):
    response = users(admin)

    assert response.status_code == 200
    body = response.json()
    assert (body["count"], body["page"], body["page_size"]) == (2, 1, 20)
    row = next(r for r in body["results"] if r["pseudo"] == "marie")
    assert set(row) == {
        "id",
        "pseudo",
        "fullname",
        "created_at",
        "karaoke_count",
        "is_globally_banned",
        "is_verified",
        "role",
        "event_status",
    }
    assert row["event_status"] is None
    assert row["is_verified"] is True
    assert (row["fullname"], row["karaoke_count"], row["is_globally_banned"]) == (
        "Marie Curie",
        0,
        False,
    )


def test_the_list_is_paginated_and_a_page_past_the_end_is_empty(admin):
    for number in range(4):
        sign_up(f"user{number}")

    first = users(admin, page=1, page_size=2).json()
    last = users(admin, page=3, page_size=2).json()
    beyond = users(admin, page=9, page_size=2).json()

    assert (first["count"], len(first["results"])) == (5, 2)
    assert len(last["results"]) == 1
    assert (beyond["count"], beyond["results"]) == (5, [])


def test_the_page_size_is_capped_and_a_bad_page_is_refused(admin):
    assert users(admin, page_size=51).status_code == 400
    assert users(admin, page_size=0).status_code == 400
    assert users(admin, page=0).status_code == 400
    assert users(admin, page=10**30).status_code == 400


def test_search_finds_pseudo_or_fullname_ignoring_case(admin, marie):
    sign_up("zed")

    assert pseudos(users(admin, search="MARIE")) == ["marie"]
    assert pseudos(users(admin, search="zed curie")) == ["zed"]
    assert pseudos(users(admin, search="curie")) == ["admin", "marie", "zed"]
    assert pseudos(users(admin, search="nobody")) == []


def test_karaoke_count_counts_events_the_user_is_going_to(admin, marie):
    client, marie_id = marie
    for starts_in in (10, 20):
        join(
            client,
            create_event(admin, starts_in=timedelta(days=starts_in)),
            placement="accepted",
            admin_client=admin,
            participant_id=marie_id,
        )
    join(
        client,
        create_event(admin, starts_in=timedelta(days=30)),
        placement="waiting",
        admin_client=admin,
        participant_id=marie_id,
    )

    row = next(r for r in users(admin).json()["results"] if r["pseudo"] == "marie")

    assert row["karaoke_count"] == 2


def test_status_filters_users_for_the_chosen_event(admin, marie):
    client, marie_id = marie
    bob_body = sign_up("bob")
    bob, bob_id = as_user(bob_body), bob_body["participant_id"]
    sign_up("carol")
    event = create_event(admin)
    join(client, event, placement="accepted", admin_client=admin, participant_id=marie_id)
    join(bob, event, placement="waiting", admin_client=admin, participant_id=bob_id)
    carol_id = users(admin, search="carol").json()["results"][0]["id"]
    admin.post(
        reverse("karaoke-admin-bans", args=[carol_id]), {"event_id": event["id"]}, format="json"
    )

    def found(status):
        return pseudos(users(admin, status=status, event_id=event["id"]))

    assert found("going") == ["marie"]
    assert found("waiting") == ["bob"]
    assert found("banned_from_event") == ["carol"]
    assert found("not_going") == []


def test_rows_show_the_status_for_the_chosen_event_and_null_without_one(admin, marie):
    client, marie_id = marie
    bob_body = sign_up("bob")
    bob, bob_id = as_user(bob_body), bob_body["participant_id"]
    sign_up("carol")
    sign_up("dave")
    event = create_event(admin)
    join(client, event, placement="accepted", admin_client=admin, participant_id=marie_id)
    join(bob, event, placement="waiting", admin_client=admin, participant_id=bob_id)
    carol_id = users(admin, search="carol").json()["results"][0]["id"]
    admin.post(
        reverse("karaoke-admin-bans", args=[carol_id]), {"event_id": event["id"]}, format="json"
    )

    rows = users(admin, event_id=event["id"]).json()["results"]
    without_event = users(admin).json()["results"]

    assert {r["pseudo"]: r["event_status"] for r in rows if r["pseudo"] != "admin"} == {
        "marie": "going",
        "bob": "waiting",
        "carol": "banned",
        "dave": "not_signed_up",
    }
    assert {r["event_status"] for r in without_event} == {None}


def test_not_going_finds_the_user_who_said_no(admin, marie):
    client, _ = marie
    event = create_event(admin)
    url = reverse("karaoke-participation", args=[event["id"]])
    client.post(url, {"invites": 0}, format="json")
    assert client.patch(url, {"intent": "not_going"}, format="json").status_code == 200

    assert pseudos(users(admin, status="not_going", event_id=event["id"])) == ["marie"]


def test_globally_banned_lists_global_bans_only_and_needs_no_event(admin, marie):
    _, marie_id = marie
    bob_id = sign_up("bob")["participant_id"]
    event = create_event(admin)
    admin.post(reverse("karaoke-admin-bans", args=[marie_id]), {}, format="json")
    admin.post(
        reverse("karaoke-admin-bans", args=[bob_id]), {"event_id": event["id"]}, format="json"
    )

    response = users(admin, status="globally_banned")

    assert pseudos(response) == ["marie"]
    assert response.json()["results"][0]["is_globally_banned"] is True


def test_an_event_status_without_an_event_is_an_empty_page_not_an_error(admin, marie):
    for status in ("going", "not_going", "waiting", "banned_from_event"):
        response = users(admin, status=status)

        assert response.status_code == 200
        assert (response.json()["count"], response.json()["results"]) == (0, [])


def test_an_unknown_event_is_not_found_and_a_bad_status_or_event_id_is_refused(admin):
    assert users(admin, status="going", event_id=str(uuid.uuid4())).status_code == 404
    assert users(admin, event_id=str(uuid.uuid4())).status_code == 404
    assert users(admin, status="dancing").status_code == 400
    assert users(admin, status="going", event_id="not-a-uuid").status_code == 400


@pytest.mark.parametrize("status", ["going", None])
def test_the_list_reads_the_same_number_of_queries_whatever_the_number_of_users(admin, status):
    event = create_event(admin)

    def add_going_users(first: int, last: int) -> None:
        for number in range(first, last):
            body = sign_up(f"user{number}")
            join(
                as_user(body),
                event,
                placement="accepted",
                admin_client=admin,
                participant_id=body["participant_id"],
            )

    def queries_for_a_full_page() -> tuple[int, int]:
        with CaptureQueriesContext(connection) as queries:
            params = {"page_size": 50, "event_id": event["id"], "search": "user"}
            response = users(admin, **params, **({"status": status} if status else {}))
        return len(queries), len(response.json()["results"])

    add_going_users(0, 3)
    few_queries, few_rows = queries_for_a_full_page()
    add_going_users(3, 12)
    many_queries, many_rows = queries_for_a_full_page()

    assert (few_rows, many_rows) == (3, 12)
    assert few_queries == many_queries
    # Sign-in check, event lookup, count, page, karaoke counts, bans, the event's sign-ups.
    assert many_queries <= 9


def test_non_admin_gets_401_and_anonymous_404_on_the_list(marie):
    client, _ = marie

    assert users(client).status_code == 401
    assert users(SecureAPIClient()).status_code == 404


# the detail


def test_admin_reads_a_user_with_events_and_ban_state(admin, marie):
    client, marie_id = marie
    going, banned_only = create_event(admin), create_event(admin, starts_in=timedelta(days=20))
    join(client, going, placement="accepted", admin_client=admin, participant_id=marie_id)
    admin.post(
        reverse("karaoke-admin-bans", args=[marie_id]),
        {"event_id": banned_only["id"]},
        format="json",
    )

    response = admin.get(reverse("karaoke-admin-user", args=[marie_id]))

    assert response.status_code == 200
    body = response.json()
    assert (body["pseudo"], body["fullname"], body["is_staff"], body["is_globally_banned"]) == (
        "marie",
        "Marie Curie",
        False,
        False,
    )
    by_event = {e["event_id"]: e for e in body["events"]}
    assert (by_event[going["id"]]["intent"], by_event[going["id"]]["placement"]) == (
        "going",
        "accepted",
    )
    assert by_event[going["id"]]["is_banned"] is False
    assert by_event[banned_only["id"]]["is_banned"] is True
    assert by_event[banned_only["id"]]["placement"] is None


def test_the_detail_shows_a_global_ban_and_the_admin_role(admin_and_id, marie):
    admin, admin_id = admin_and_id
    _, marie_id = marie
    admin.post(reverse("karaoke-admin-bans", args=[marie_id]), {}, format="json")

    assert admin.get(reverse("karaoke-admin-user", args=[marie_id])).json()["is_globally_banned"]
    assert admin.get(reverse("karaoke-admin-user", args=[admin_id])).json()["is_staff"] is True


def test_the_detail_of_an_unknown_user_is_not_found(admin):
    assert admin.get(reverse("karaoke-admin-user", args=[uuid.uuid4()])).status_code == 404


def test_non_admin_gets_401_and_anonymous_404_on_the_detail(marie):
    client, marie_id = marie
    url = reverse("karaoke-admin-user", args=[marie_id])

    assert client.get(url).status_code == 401
    assert SecureAPIClient().get(url).status_code == 404


# delete


def test_admin_deletes_a_user_and_everything_that_points_at_them(admin, marie):
    client, marie_id = marie
    event = create_event(admin)
    join(client, event, placement="accepted", admin_client=admin, participant_id=marie_id)
    admin.post(
        reverse("karaoke-admin-bans", args=[marie_id]), {"event_id": event["id"]}, format="json"
    )

    response = admin.delete(reverse("karaoke-admin-user", args=[marie_id]))

    assert response.status_code == 204
    assert admin.get(reverse("karaoke-admin-user", args=[marie_id])).status_code == 404
    assert pseudos(users(admin)) == ["admin"]
    roster = admin.get(reverse("karaoke-admin-roster", args=[event["id"]])).json()
    assert roster["rows"] == []


def test_a_deleted_user_can_no_longer_sign_in_or_use_their_token(admin, marie):
    client, marie_id = marie
    admin.delete(reverse("karaoke-admin-user", args=[marie_id]))

    sign_in = SecureAPIClient().post(
        reverse("auth-sign-in"), {"pseudo": "marie", "password": PASSWORD}, format="json"
    )

    assert sign_in.status_code == 401
    assert client.get(reverse("karaoke-events")).status_code == 401


def test_the_pseudo_of_a_deleted_user_can_be_taken_again(admin, marie):
    _, marie_id = marie
    admin.delete(reverse("karaoke-admin-user", args=[marie_id]))

    assert sign_up("marie")["participant_id"] != marie_id


def test_an_admin_cannot_delete_themselves(admin_and_id):
    admin, admin_id = admin_and_id

    response = admin.delete(reverse("karaoke-admin-user", args=[admin_id]))

    assert response.status_code == 409
    assert admin.get(reverse("karaoke-admin-user", args=[admin_id])).status_code == 200


def test_an_admin_cannot_delete_another_admin(admin):
    _, other_id = make_admin("other")

    response = admin.delete(reverse("karaoke-admin-user", args=[other_id]))

    assert response.status_code == 409
    assert admin.get(reverse("karaoke-admin-user", args=[other_id])).status_code == 200


def test_deleting_an_unknown_user_is_not_found(admin):
    assert admin.delete(reverse("karaoke-admin-user", args=[uuid.uuid4()])).status_code == 404


def test_non_admin_gets_401_and_anonymous_404_when_deleting_and_the_user_stays(admin, marie):
    client, marie_id = marie
    url = reverse("karaoke-admin-user", args=[marie_id])

    assert client.delete(url).status_code == 401
    assert SecureAPIClient().delete(url).status_code == 404
    assert admin.get(url).status_code == 200


# the dashboard


def dashboard(client):
    return client.get(reverse("karaoke-admin-dashboard"))


def test_the_dashboard_counts_users_events_signups_and_bans(admin, marie):
    client, marie_id = marie
    bob_body = sign_up("bob")
    bob, bob_id = as_user(bob_body), bob_body["participant_id"]
    carol_id = sign_up("carol")["participant_id"]
    open_event = create_event(admin)
    create_event(admin, starts_in=timedelta(days=-1))
    join(client, open_event, placement="accepted", admin_client=admin, participant_id=marie_id)
    join(bob, open_event, placement="waiting", admin_client=admin, participant_id=bob_id)
    admin.post(reverse("karaoke-admin-bans", args=[carol_id]), {}, format="json")
    admin.post(
        reverse("karaoke-admin-bans", args=[bob_id]), {"event_id": open_event["id"]}, format="json"
    )

    response = dashboard(admin)

    assert response.status_code == 200
    assert response.json() == {
        "users": 4,
        "globally_banned_users": 1,
        "open_events": 1,
        "closed_events": 1,
        "signups": {"going": 1, "waiting": 0, "not_going": 1, "refused": 0},
        "event_bans": 1,
    }


def test_the_dashboard_of_a_site_with_only_the_admin_is_mostly_zeros(admin):
    assert dashboard(admin).json() == {
        "users": 1,
        "globally_banned_users": 0,
        "open_events": 0,
        "closed_events": 0,
        "signups": {"going": 0, "waiting": 0, "not_going": 0, "refused": 0},
        "event_bans": 0,
    }


def test_non_admin_gets_401_and_anonymous_404_on_the_dashboard(marie):
    client, _ = marie

    assert dashboard(client).status_code == 401
    assert dashboard(SecureAPIClient()).status_code == 404


def test_the_dashboard_reads_the_same_number_of_queries_whatever_the_number_of_users(admin):
    event = create_event(admin)

    def add_going_users(first: int, last: int) -> None:
        for number in range(first, last):
            body = sign_up(f"user{number}")
            join(
                as_user(body),
                event,
                placement="accepted",
                admin_client=admin,
                participant_id=body["participant_id"],
            )

    def queries_and_going() -> tuple[int, int]:
        with CaptureQueriesContext(connection) as queries:
            response = dashboard(admin)
        return len(queries), response.json()["signups"]["going"]

    add_going_users(0, 3)
    few_queries, few_going = queries_and_going()
    add_going_users(3, 12)
    many_queries, many_going = queries_and_going()

    assert (few_going, many_going) == (3, 12)
    assert few_queries == many_queries
    # Sign-in check, then one query for each of events, users, banned users, sign-ups and bans.
    assert many_queries <= 8


def test_rows_carry_the_role_and_role_narrows_the_list(admin, marie):
    rows = {
        row["pseudo"]: row["role"]
        for row in admin.get(reverse("karaoke-admin-users")).json()["results"]
    }
    assert rows["marie"] == "participant"
    assert rows["admin"] == "admin"

    only_admins = admin.get(reverse("karaoke-admin-users"), {"role": "admin"}).json()
    assert [row["pseudo"] for row in only_admins["results"]] == ["admin"]
    assert only_admins["count"] == 1

    nobody_is_a_guest = admin.get(reverse("karaoke-admin-users"), {"role": "guest"}).json()
    assert nobody_is_a_guest["count"] == 0


def test_a_role_that_does_not_exist_is_refused(admin):
    response = admin.get(reverse("karaoke-admin-users"), {"role": "king"})

    assert response.status_code == 400
