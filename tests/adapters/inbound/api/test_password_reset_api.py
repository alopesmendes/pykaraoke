"""The password reset routes: the public request and confirm, and the admin's three routes.

The suite runs with DEBUG on, so the link goes to Django's mail outbox. Nothing reaches a provider.
"""

import re

import pytest
from django.urls import reverse
from rest_framework.test import APIClient

from pykaraoke.composition import password_reset_composition
from tests.fakes.builders.account_builders import PASSWORD
from tests.fakes.builders.api_builders import promote_to_admin, verify
from tests.fakes.gateways.fake_password_reset_link_sender import FakePasswordResetLinkSender

pytestmark = pytest.mark.django_db

ADDRESS = "marie@example.com"
NEW_PASSWORD = "Nouveau-mot-de-passe-2"
ORIGIN = "https://karaoke.example"
PAGE = f"{ORIGIN}/reset-password.html"


class SecureAPIClient(APIClient):
    """Production redirects plain HTTP to HTTPS, so the tests talk HTTPS by default."""

    def generic(self, method, path, data="", content_type="application/octet-stream", **extra):
        extra.setdefault("secure", True)
        return super().generic(method, path, data, content_type, **extra)


@pytest.fixture(autouse=True)
def email_on(settings):
    settings.DEBUG = True
    settings.FRONTEND_ORIGIN = ORIGIN


def sign_up(pseudo: str) -> dict:
    response = SecureAPIClient().post(
        reverse("auth-sign-up"),
        {"fullname": f"{pseudo.title()} Curie", "pseudo": pseudo, "password": PASSWORD},
        format="json",
    )
    assert response.status_code == 201
    return response.json()


def as_user(body: dict) -> SecureAPIClient:
    client = SecureAPIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {body['access_token']}")
    return client


@pytest.fixture
def marie_body():
    return sign_up("marie")


@pytest.fixture
def admin():
    body = sign_up("admin")
    body.update(promote_to_admin("admin", PASSWORD))
    verify(body["participant_id"])
    return as_user(body)


def ask(pseudo="marie", email=ADDRESS, language="fr"):
    return SecureAPIClient().post(
        reverse("auth-password-reset"),
        {"pseudo": pseudo, "email": email, "language": language},
        format="json",
    )


def pending(admin_client):
    return admin_client.get(reverse("karaoke-admin-password-resets")).json()


def accept(admin_client, participant_id):
    return admin_client.post(reverse("karaoke-admin-password-reset-accept", args=[participant_id]))


def link_token(mailoutbox) -> str:
    [mail] = mailoutbox
    match = re.search(r"#token=([A-Za-z0-9_-]+)", mail.body)
    assert match
    return match.group(1)


def confirm(token, password=NEW_PASSWORD):
    return SecureAPIClient().post(
        reverse("auth-password-reset-confirm"),
        {"token": token, "password": password},
        format="json",
    )


def sign_in(pseudo, password):
    return SecureAPIClient().post(
        reverse("auth-sign-in"), {"pseudo": pseudo, "password": password}, format="json"
    )


# --- the request -------------------------------------------------------------


def test_a_known_and_an_unknown_pseudo_get_the_same_answer(marie_body):
    known = ask("marie")
    unknown = ask("nobody")

    assert known.status_code == unknown.status_code == 202
    assert known.content == unknown.content
    assert known["Cache-Control"] == unknown["Cache-Control"] == "no-store"


def test_an_unknown_pseudo_leaves_no_request_behind(admin):
    assert ask("nobody").status_code == 202

    assert pending(admin) == []


def test_a_request_for_a_known_account_waits_for_an_admin(admin, marie_body):
    assert ask().status_code == 202

    [row] = pending(admin)
    assert row["participant_id"] == marie_body["participant_id"]
    assert row["pseudo"] == "marie"
    assert row["fullname"] == "Marie Curie"
    assert row["email"] == ADDRESS
    assert "created_at" in row


def test_a_second_request_inside_the_wait_is_refused_and_the_first_stays(admin, marie_body):
    assert ask().status_code == 202
    assert ask(email="other@example.com").status_code == 202

    [row] = pending(admin)
    assert row["email"] == ADDRESS


def test_a_malformed_address_gets_the_same_202_and_saves_nothing(admin):
    response = ask(email="not-an-email")

    assert response.status_code == 202
    assert response.content == ask("nobody").content
    assert pending(admin) == []


# --- the admin's list and decisions -----------------------------------------


def test_the_admin_list_answers_404_to_anonymous_and_401_to_a_participant(marie_body):
    url = reverse("karaoke-admin-password-resets")

    assert SecureAPIClient().get(url).status_code == 404
    assert as_user(marie_body).get(url).status_code == 401


@pytest.mark.parametrize(
    "route", ["karaoke-admin-password-reset-accept", "karaoke-admin-password-reset-refuse"]
)
def test_the_admin_decisions_answer_404_to_anonymous_and_401_to_a_participant(marie_body, route):
    url = reverse(route, args=[marie_body["participant_id"]])

    assert SecureAPIClient().post(url).status_code == 404
    assert as_user(marie_body).post(url).status_code == 401


def test_accepting_sends_the_link_to_the_typed_address_and_removes_the_request(
    admin, marie_body, mailoutbox
):
    ask()

    response = accept(admin, marie_body["participant_id"])

    assert response.status_code == 204
    assert pending(admin) == []
    [mail] = mailoutbox
    assert mail.to == [ADDRESS]
    assert f"{PAGE}#token=" in mail.body


def test_a_link_the_provider_refuses_keeps_the_request_for_a_retry(admin, marie_body, monkeypatch):
    ask()
    failing = FakePasswordResetLinkSender()
    failing.fail_next = True
    monkeypatch.setattr(password_reset_composition, "password_reset_link_sender", lambda: failing)

    refused = accept(admin, marie_body["participant_id"])

    assert refused.status_code == 503
    assert refused.json()["code"] == "link_not_sent"
    assert len(pending(admin)) == 1

    retried = accept(admin, marie_body["participant_id"])

    assert retried.status_code == 204
    assert failing.count() == 1


def test_accepting_a_request_that_is_not_pending_answers_404(admin, marie_body):
    response = accept(admin, marie_body["participant_id"])

    assert response.status_code == 404


def test_refusing_deletes_the_request_and_sends_nothing(admin, marie_body, mailoutbox):
    ask()

    response = admin.post(
        reverse("karaoke-admin-password-reset-refuse", args=[marie_body["participant_id"]])
    )

    assert response.status_code == 204
    assert pending(admin) == []
    assert mailoutbox == []


# --- the confirm ------------------------------------------------------------


def test_a_link_sets_the_new_password_and_signs_nobody_in(admin, marie_body, mailoutbox):
    ask()
    accept(admin, marie_body["participant_id"])

    response = confirm(link_token(mailoutbox))

    assert response.status_code == 204
    assert response.content == b""
    assert response["Cache-Control"] == "no-store"
    assert sign_in("marie", NEW_PASSWORD).status_code == 200
    assert sign_in("marie", PASSWORD).status_code == 401


def test_a_link_works_once(admin, marie_body, mailoutbox):
    ask()
    accept(admin, marie_body["participant_id"])
    token = link_token(mailoutbox)
    assert confirm(token).status_code == 204

    again = confirm(token, password="Troisieme-mot-3")

    assert again.status_code == 400
    assert again.json()["code"] == "invalid_token"


def test_an_unknown_link_answers_400_invalid_token():
    response = confirm("not-a-real-token")

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_token"
    assert response["Cache-Control"] == "no-store"


def test_a_password_breaking_the_rules_answers_400_and_the_link_still_works(
    admin, marie_body, mailoutbox
):
    ask()
    accept(admin, marie_body["participant_id"])
    token = link_token(mailoutbox)

    refused = confirm(token, password="court")

    assert refused.status_code == 400
    assert refused.json()["code"] == "invalid_password"
    assert confirm(token).status_code == 204
