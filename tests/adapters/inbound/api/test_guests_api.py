"""The guest routes: the admin's sheet import, and the guest sign-in by pseudo."""

import json
from datetime import timedelta

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from adapters.inbound.api.karaoke.serializers.guest_serializers import (
    GuestImportRowsRequestSerializer,
)
from adapters.outbound.db.karaoke.models.event_model import EventModel
from domain.karaoke.entities.participation_entity import RESPONSE_ID_MAX_LENGTH
from tests.fakes.builders.account_builders import PASSWORD
from tests.fakes.builders.api_builders import promote_to_admin, verify

pytestmark = pytest.mark.django_db

HEADER = "Horodateur,Pseudo,Nom & Prénom,Statut,Invités,Total Personnes,Remarques,ID Réponse"
LOCALES = ("fr", "ja")


class SecureAPIClient(APIClient):
    def generic(self, method, path, data="", content_type="application/octet-stream", **extra):
        extra.setdefault("secure", True)
        return super().generic(method, path, data, content_type, **extra)


def signed_in(body: dict) -> APIClient:
    client = SecureAPIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {body['access_token']}")
    return client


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


def admin_client() -> APIClient:
    body = sign_up("admin")
    body.update(promote_to_admin("admin", PASSWORD))
    verify(body["participant_id"])
    return signed_in(body)


def sheet(*rows: str) -> SimpleUploadedFile:
    content = "\n".join([HEADER, *rows]).encode("utf-8")
    return SimpleUploadedFile("sheet.csv", content, content_type="text/csv")


def evening(days_ahead: int = 30) -> str:
    return (timezone.now() + timedelta(days=days_ahead)).date().isoformat()


def import_sheet(client, event_date, file):
    return client.post(
        reverse("karaoke-admin-guests-import"),
        {"event_date": event_date, "file": file},
        format="multipart",
    )


def test_admin_imports_csv_with_event_date():
    client = admin_client()
    day = evening()

    response = import_sheet(
        client,
        day,
        sheet(
            "2027-01-01,sakura,Sakura Tanaka,Confirmé,2,3,,R1",
            "2027-01-01,nana,Nana Ito,En attente,0,1,,R2",
        ),
    )

    assert response.status_code == 200
    assert response.json() == {"created": 2, "updated": 0, "skipped": 0, "errors": []}


def test_import_is_refused_when_caller_is_not_admin():
    participant = signed_in(sign_up("marie"))
    file = sheet("2027-01-01,sakura,Sakura Tanaka,Confirmé,0,1,,R1")

    assert import_sheet(participant, evening(), file).status_code == 401
    assert import_sheet(SecureAPIClient(), evening(), file).status_code == 404


def test_import_answers_400_when_the_file_is_not_a_sheet_export():
    client = admin_client()
    not_a_sheet = SimpleUploadedFile("sheet.csv", b"name,score\nmarie,3\n", content_type="text/csv")

    response = import_sheet(client, evening(), not_a_sheet)

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_csv"


def test_import_refuses_a_file_that_is_not_csv():
    client = admin_client()
    text_file = SimpleUploadedFile("sheet.txt", b"", content_type="text/plain")

    response = import_sheet(client, evening(), text_file)

    assert response.status_code == 400


def test_guest_signs_in_with_the_pseudo_and_sees_only_the_events_of_the_import():
    client = admin_client()
    first = evening(30)
    second = evening(60)
    import_sheet(client, first, sheet("2027-01-01,sakura,Sakura Tanaka,Confirmé,0,1,,R1"))
    import_sheet(client, second, sheet("2027-01-01,nana,Nana Ito,Confirmé,0,1,,R2"))

    response = SecureAPIClient().post(
        reverse("auth-sign-in-guest"), {"pseudo": "Sakura"}, format="json"
    )

    assert response.status_code == 200
    guest = signed_in(response.json())
    events = guest.get(reverse("karaoke-events")).json()
    assert len(events) == 1
    assert events[0]["starts_at"].startswith(f"{first}T")


def test_guest_sign_in_refuses_an_unknown_pseudo_with_a_code():
    response = SecureAPIClient().post(
        reverse("auth-sign-in-guest"), {"pseudo": "nobody"}, format="json"
    )

    assert response.status_code == 401
    assert response.json()["code"] == "guest_not_found"


def test_guest_sign_in_error_is_translated_in_french_and_japanese():
    from pathlib import Path

    locales = Path(__file__).resolve().parents[4] / "frontend" / "locales"
    for language in LOCALES:
        strings = json.loads((locales / f"{language}.json").read_text(encoding="utf-8"))
        assert strings.get("guest.notFound"), language


def guest_linked_to_one_evening(pseudo: str = "sakura"):
    """An admin imports one evening for one guest, and a second evening the guest is not on."""
    client = admin_client()
    linked = evening(30)
    other = evening(60)
    import_sheet(client, linked, sheet(f"2027-01-01,{pseudo},Sakura Tanaka,Confirmé,0,1,,R1"))
    import_sheet(client, other, sheet("2027-01-01,nana,Nana Ito,Confirmé,0,1,,R2"))
    events = {
        event["starts_at"][:10]: event["id"]
        for event in client.get(reverse("karaoke-admin-events")).json()
    }
    token = (
        SecureAPIClient()
        .post(reverse("auth-sign-in-guest"), {"pseudo": pseudo}, format="json")
        .json()
    )
    return signed_in(token), events[linked], events[other]


def test_guest_is_refused_every_event_route_except_the_list():
    guest, _linked, other = guest_linked_to_one_evening()

    assert guest.get(reverse("karaoke-event", kwargs={"event_id": other})).status_code == 404
    assert (
        guest.post(
            reverse("karaoke-participation", kwargs={"event_id": other}),
            {"intent": "going", "invites": 0},
            format="json",
        ).status_code
        == 404
    )
    assert guest.get(reverse("karaoke-playlist", kwargs={"event_id": other})).status_code == 404


def test_guest_reads_the_event_they_are_linked_to_but_cannot_change_it():
    guest, linked, _other = guest_linked_to_one_evening()

    detail = guest.get(reverse("karaoke-event", kwargs={"event_id": linked}))
    own = guest.get(reverse("karaoke-participation", kwargs={"event_id": linked}))
    change = guest.post(
        reverse("karaoke-participation", kwargs={"event_id": linked}),
        {"intent": "going", "invites": 0},
        format="json",
    )

    assert (detail.status_code, own.status_code) == (200, 200)
    assert detail.json()["title"] == "Karaoke"
    assert own.json()["placement"] == "accepted"
    assert change.status_code == 404


def test_guest_profile_carries_the_guest_role():
    guest, _linked, _other = guest_linked_to_one_evening()

    assert guest.get(reverse("karaoke-me")).json()["role"] == "guest"


def test_json_row_list_imports_like_the_file():
    client = admin_client()
    response = client.post(
        reverse("karaoke-admin-guests-import"),
        {
            "event_date": evening(30),
            "rows": [
                {
                    "pseudo": "sakura",
                    "fullname": "Sakura Tanaka",
                    "status": "Confirmé",
                    "invites": "1",
                    "response_id": "R1",
                },
            ],
        },
        format="json",
    )

    assert response.status_code == 200
    assert response.json()["created"] == 1


def test_json_row_list_reports_a_bad_row_and_keeps_the_others():
    client = admin_client()
    response = client.post(
        reverse("karaoke-admin-guests-import"),
        {
            "event_date": evening(30),
            "rows": [
                {
                    "pseudo": "sakura",
                    "fullname": "Sakura Tanaka",
                    "status": "Confirmé",
                    "invites": "0",
                    "response_id": "R1",
                },
                {
                    "pseudo": "nana",
                    "fullname": "Nana Ito",
                    "status": "Peut-être",
                    "invites": "0",
                    "response_id": "R2",
                },
            ],
        },
        format="json",
    )

    body = response.json()
    assert (body["created"], body["errors"][0]["line"], body["errors"][0]["code"]) == (
        1,
        2,
        "unknown_status",
    )


def test_import_refuses_a_response_id_longer_than_the_column():
    client = admin_client()
    long_id = "x" * (RESPONSE_ID_MAX_LENGTH + 1)

    response = import_sheet(
        client, evening(30), sheet(f"2027-01-01,sakura,Sakura Tanaka,Confirmé,0,1,,{long_id}")
    )

    body = response.json()
    assert (body["created"], body["errors"][0]["code"]) == (0, "invalid_response_id")


def test_a_guest_is_listed_with_the_guest_role_and_cannot_be_banned():
    client = admin_client()
    linked = evening(30)
    import_sheet(client, linked, sheet("2027-01-01,sakura,Sakura Tanaka,Confirmé,0,1,,R1"))
    event_id = next(
        event["id"]
        for event in client.get(reverse("karaoke-admin-events")).json()
        if event["starts_at"][:10] == linked
    )
    row = client.get(reverse("karaoke-admin-roster", args=[event_id])).json()["rows"][0]

    response = client.post(
        reverse("karaoke-admin-bans", args=[row["participant_id"]]),
        {"event_id": event_id},
        format="json",
    )

    assert row["role"] == "guest"
    assert response.status_code == 409


def test_guest_reads_the_playlist_and_adds_a_song():
    guest, linked, _other = guest_linked_to_one_evening()
    playlist = reverse("karaoke-playlist", kwargs={"event_id": linked})
    song = {"url": "https://www.youtube.com/watch?v=abcdefghijk", "title": "Song"}

    assert guest.get(playlist).status_code == 200
    assert (
        guest.get(reverse("karaoke-playlist-budget", kwargs={"event_id": linked})).status_code
        == 200
    )
    assert guest.post(playlist, {**song, "duration_seconds": 200}, format="json").status_code == 201


def test_a_guest_and_another_singer_duet_a_song():
    guest, linked, _other = guest_linked_to_one_evening()
    ana = signed_in(sign_up("ana"))
    # A sign-up after the deadline is accepted at once, so the singer can add a song.
    EventModel.objects.filter(id=linked).update(signup_deadline=timezone.now() - timedelta(days=1))
    assert (
        ana.post(reverse("karaoke-participation", kwargs={"event_id": linked}), {}, format="json")
    ).status_code == 201
    song = ana.post(
        reverse("karaoke-playlist", kwargs={"event_id": linked}),
        {"url": "https://www.youtube.com/watch?v=abcdefghijk", "duration_seconds": 180},
        format="json",
    )
    song_id = song.json()["id"]

    asked = guest.post(
        reverse("karaoke-duet-requests", kwargs={"event_id": linked, "song_id": song_id})
    )
    answer = ana.patch(
        reverse(
            "karaoke-duet-request",
            kwargs={"event_id": linked, "request_id": asked.json()["id"]},
        ),
        {"status": "accepted"},
        format="json",
    )

    inbox = reverse("karaoke-duet-inbox", kwargs={"event_id": linked})
    assert asked.status_code == 201
    assert answer.status_code == 200
    assert ana.get(inbox).status_code == 200
    # The inbox lists the song owners' requests: a guest with no song of their own is refused.
    assert guest.get(inbox).status_code == 403


SYNC_TOKEN = "sync-token-for-tests-0123456789abcdef"
SYNC_ROW = {
    "pseudo": "sakura",
    "fullname": "Sakura Tanaka",
    "status": "Confirmé",
    "invites": "0",
    "response_id": "R1",
}


@pytest.fixture
def sync_token(settings):
    settings.KARAOKE_SYNC_TOKEN = SYNC_TOKEN
    return SYNC_TOKEN


def sync_client(token: str = SYNC_TOKEN) -> SecureAPIClient:
    client = SecureAPIClient()
    client.credentials(HTTP_X_SYNC_TOKEN=token)
    return client


def push_rows(client, event_date: str, rows: list[dict]):
    return client.post(
        reverse("karaoke-admin-guests-import"),
        {"event_date": event_date, "rows": rows},
        format="json",
    )


def test_import_guests_accepts_a_valid_sync_token(sync_token):
    response = push_rows(sync_client(), evening(30), [SYNC_ROW])

    assert response.status_code == 200
    assert response.json()["created"] == 1


def test_import_guests_rejects_a_wrong_sync_token(sync_token):
    response = push_rows(sync_client("not-the-token"), evening(30), [SYNC_ROW])

    assert response.status_code == 404


def test_import_is_refused_when_no_sync_token_is_configured(settings):
    settings.KARAOKE_SYNC_TOKEN = ""

    # A blank header must not match a blank setting: without a configured token, nothing gets in.
    assert push_rows(sync_client(""), evening(30), [SYNC_ROW]).status_code == 404
    assert push_rows(sync_client(SYNC_TOKEN), evening(30), [SYNC_ROW]).status_code == 404


def test_sync_token_is_refused_on_other_admin_endpoints(sync_token):
    client = sync_client()

    assert client.get(reverse("karaoke-admin-dashboard")).status_code == 404
    assert client.get(reverse("karaoke-admin-events")).status_code == 404


def test_import_guests_changes_nothing_when_the_same_json_rows_are_sent_twice(sync_token):
    client = sync_client()
    linked = evening(30)
    first = push_rows(client, linked, [SYNC_ROW])
    second = push_rows(client, linked, [SYNC_ROW])

    assert first.json()["created"] == 1
    second_report = second.json()
    assert second_report["created"] == 0
    assert second_report["updated"] == 0
    assert second_report["errors"] == []

    admin = admin_client()
    event_id = next(
        event["id"]
        for event in admin.get(reverse("karaoke-admin-events")).json()
        if event["starts_at"][:10] == linked
    )
    roster = admin.get(reverse("karaoke-admin-roster", args=[event_id])).json()["rows"]
    assert [row["pseudo"] for row in roster] == ["sakura"]


def test_import_rows_replace_defaults_to_false():
    serializer = GuestImportRowsRequestSerializer(
        data={"event_date": evening(30), "rows": [SYNC_ROW]}
    )

    assert serializer.is_valid(), serializer.errors
    assert serializer.validated_data["replace"] is False


def test_json_replace_flag_removes_the_sheet_guests_missing_from_the_push():
    client = admin_client()
    linked = evening(30)
    push_rows(client, linked, [SYNC_ROW, {**SYNC_ROW, "pseudo": "nana", "response_id": "R2"}])

    response = client.post(
        reverse("karaoke-admin-guests-import"),
        {"event_date": linked, "rows": [SYNC_ROW], "replace": True},
        format="json",
    )

    assert response.status_code == 200
    event_id = next(
        event["id"]
        for event in client.get(reverse("karaoke-admin-events")).json()
        if event["starts_at"][:10] == linked
    )
    roster = client.get(reverse("karaoke-admin-roster", args=[event_id])).json()["rows"]
    assert [row["pseudo"] for row in roster] == ["sakura"]
