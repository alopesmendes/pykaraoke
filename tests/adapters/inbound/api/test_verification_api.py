"""The verification routes, the `account_unverified` wall, and the admin's validation.

The suite blanks the Brevo keys (see pyproject), and these tests turn DEBUG on, so the code goes
to Django's local mail outbox. Nothing here reaches a provider.
"""

import logging
import re
import uuid
from datetime import timedelta

import pytest
from django.urls import URLPattern, URLResolver, get_resolver, reverse
from django.utils import timezone
from rest_framework.test import APIClient

from adapters.inbound.api.karaoke.permissions import IsParticipant, IsSignedIn
from adapters.outbound.db.karaoke.models.ban_model import BanModel
from adapters.outbound.db.karaoke.models.verification_code_model import VerificationCodeModel
from adapters.outbound.db.karaoke.repositories.participant_repository_impl import (
    ParticipantRepositoryImpl,
)
from adapters.outbound.security.password_hasher_impl import PasswordHasherImpl
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from pykaraoke.composition import verification_composition
from tests.fakes.builders.account_builders import PASSWORD
from tests.fakes.builders.api_builders import verify
from tests.fakes.gateways.fake_verification_code_sender import FakeVerificationCodeSender

pytestmark = pytest.mark.django_db

ADDRESS = "marie@example.com"


class SecureAPIClient(APIClient):
    """Production redirects plain HTTP to HTTPS, so the tests talk HTTPS by default."""

    def generic(self, method, path, data="", content_type="application/octet-stream", **extra):
        extra.setdefault("secure", True)
        return super().generic(method, path, data, content_type, **extra)


@pytest.fixture(autouse=True)
def email_on(settings):
    settings.DEBUG = True


def sign_up(pseudo: str) -> dict:
    """A new account, which is NOT verified."""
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
def marie(marie_body):
    return as_user(marie_body)


@pytest.fixture
def admin():
    body = sign_up("admin")
    ParticipantRepositoryImpl().grant_staff("admin")
    verify(body["participant_id"])
    return as_user(body)


def send_code(client, *, channel="email", contact=ADDRESS, language="fr"):
    return client.post(
        reverse("karaoke-verification"),
        {"channel": channel, "contact": contact, "language": language},
        format="json",
    )


def confirm(client, code):
    return client.post(reverse("karaoke-verification-confirm"), {"code": code}, format="json")


def code_in(mailoutbox) -> str:
    return re.search(r"\b[0-9]{6}\b", mailoutbox[-1].body).group()


def wrong_code(real: str) -> str:
    return "000000" if real != "000000" else "111111"


# --- status -----------------------------------------------------------------


def test_status_with_no_code_lists_the_channels_and_every_resend(marie):
    response = marie.get(reverse("karaoke-verification"))

    assert response.status_code == 200
    assert response.json() == {
        "channels": ["email"],
        "expires_at": None,
        "resend_at": None,
        "resends_left": 3,
    }
    assert response["Cache-Control"] == "no-store"


def test_status_lists_no_channel_when_email_is_off(marie, settings):
    settings.DEBUG = False

    assert marie.get(reverse("karaoke-verification")).json()["channels"] == []


def test_status_after_sending_gives_the_two_dates(marie):
    send_code(marie)

    body = marie.get(reverse("karaoke-verification")).json()

    assert body["expires_at"] is not None
    assert body["resend_at"] is not None
    assert body["resends_left"] == 3


# --- sending ----------------------------------------------------------------


def test_sending_emails_the_code_and_answers_202_without_the_code_or_the_address(marie, mailoutbox):
    response = send_code(marie)

    assert response.status_code == 202
    assert set(response.json()) == {"expires_at", "resend_at", "resends_left"}
    assert response["Cache-Control"] == "no-store"
    [mail] = mailoutbox
    assert mail.to == [ADDRESS]
    assert code_in(mailoutbox) not in response.content.decode()
    assert ADDRESS not in response.content.decode()


def test_the_email_is_in_the_language_asked(marie, mailoutbox):
    send_code(marie, language="ja")

    assert "認証コード" in mailoutbox[0].subject


def test_a_second_code_within_a_minute_is_refused_and_says_how_long_to_wait(marie):
    send_code(marie)

    response = send_code(marie)

    assert response.status_code == 429
    assert response.json()["code"] == "too_many_codes"
    assert 1 <= int(response["Retry-After"]) <= 60


@pytest.mark.parametrize("contact", ["marie", "marie@example", "marie @example.com", ""])
def test_a_malformed_address_is_refused_and_nothing_is_saved(marie, contact):
    response = send_code(marie, contact=contact)

    assert response.status_code == 400
    assert VerificationCodeModel.objects.count() == 0


def test_a_bad_address_has_the_invalid_contact_code(marie):
    response = send_code(marie, contact="marie@example")

    assert response.json()["code"] == "invalid_contact"


def test_sms_is_not_available_yet(marie):
    response = send_code(marie, channel="sms", contact="06 12 34 56 78")

    assert response.status_code == 400
    assert response.json()["code"] == "channel_unavailable"
    assert VerificationCodeModel.objects.count() == 0


def test_a_channel_that_is_off_is_refused_before_anything_is_saved(marie, settings):
    settings.DEBUG = False

    response = send_code(marie)

    assert response.status_code == 400
    assert response.json()["code"] == "channel_unavailable"
    assert VerificationCodeModel.objects.count() == 0


def test_a_provider_failure_answers_503_but_the_code_stays_counted(marie, monkeypatch):
    failing = FakeVerificationCodeSender(fail=True)
    monkeypatch.setattr(verification_composition, "verification_code_sender", lambda _c: failing)

    response = send_code(marie)

    assert response.status_code == 503
    assert response.json()["code"] == "code_not_sent"
    assert VerificationCodeModel.objects.count() == 1


def seed_codes(participant_id, count, *, last_code="123456"):
    """`count` codes, the last one sent a minute ago and holding `last_code`."""
    hasher = PasswordHasherImpl()
    now = timezone.now()
    for index in range(count):
        VerificationCodeModel.objects.create(
            participant_id=participant_id,
            channel=VerificationChannel.EMAIL,
            code_hash=hasher.hash(last_code if index == count - 1 else "999999"),
            sent_at=now - timedelta(minutes=(count - index) + 1),
            failed_tries=0,
        )


def test_with_every_code_used_a_new_one_is_refused_but_the_last_still_works(marie, marie_body):
    seed_codes(marie_body["participant_id"], 4)

    response = send_code(marie)

    assert response.status_code == 429
    assert response.json()["code"] == "no_resend_left"
    assert marie.get(reverse("karaoke-verification")).json()["resends_left"] == 0
    # The fourth code was sent a few minutes ago, so it is still live.
    assert confirm(marie, "123456").status_code == 204


# --- confirming -------------------------------------------------------------


def test_the_right_code_verifies_the_account_and_opens_the_site(marie, mailoutbox):
    assert marie.get(reverse("karaoke-events")).status_code == 403
    send_code(marie)

    response = confirm(marie, code_in(mailoutbox))

    assert response.status_code == 204
    assert marie.get(reverse("karaoke-me")).json()["is_verified"] is True
    assert marie.get(reverse("karaoke-events")).status_code == 200


def test_a_wrong_code_is_refused_with_the_invalid_code_answer(marie, mailoutbox):
    send_code(marie)

    response = confirm(marie, wrong_code(code_in(mailoutbox)))

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_code"


def test_after_five_wrong_tries_even_the_right_code_is_refused(marie, mailoutbox):
    send_code(marie)
    real = code_in(mailoutbox)

    for _ in range(5):
        assert confirm(marie, wrong_code(real)).status_code == 400

    refused = confirm(marie, real)
    assert refused.status_code == 400
    assert refused.json()["code"] == "invalid_code"


@pytest.mark.parametrize("typed", ["12345", "1234567", "abcdef", "12 345", ""])
def test_a_typed_code_that_is_not_six_digits_gets_the_same_answer(marie, typed):
    response = confirm(marie, typed)

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_code"


def test_confirming_with_no_code_sent_gets_the_same_answer_as_a_wrong_code(marie):
    response = confirm(marie, "123456")

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_code"


def test_a_verified_account_cannot_ask_for_or_confirm_a_code(marie, marie_body):
    verify(marie_body["participant_id"])

    assert send_code(marie).status_code == 409
    assert send_code(marie).json()["code"] == "already_verified"
    assert confirm(marie, "123456").status_code == 409


# --- who may call -----------------------------------------------------------


@pytest.mark.parametrize("name", ["karaoke-verification", "karaoke-verification-confirm"])
def test_the_verification_routes_need_a_signed_in_account(name):
    assert SecureAPIClient().post(reverse(name), {}, format="json").status_code == 401


def test_a_banned_account_is_still_refused_with_401(marie, marie_body):
    BanModel.objects.create(
        participant_id=marie_body["participant_id"], event=None, created_at=timezone.now()
    )

    assert marie.get(reverse("karaoke-verification")).status_code == 401
    assert marie.get(reverse("karaoke-me")).status_code == 401


def test_an_unverified_account_can_still_read_who_it_is_and_refresh_its_token(marie, marie_body):
    me = marie.get(reverse("karaoke-me"))
    refreshed = SecureAPIClient().post(
        reverse("karaoke-token-refresh"), {"refresh": marie_body["refresh_token"]}, format="json"
    )

    assert me.status_code == 200
    assert me.json()["is_verified"] is False
    assert refreshed.status_code == 200


def view_routes():
    """Every (path, route name, permission classes) of an API view, found by walking the urls."""

    def walk(patterns, prefix=""):
        for pattern in patterns:
            if isinstance(pattern, URLResolver):
                yield from walk(pattern.url_patterns, prefix + str(pattern.pattern))
            elif isinstance(pattern, URLPattern) and hasattr(pattern.callback, "cls"):
                path = "/" + prefix + str(pattern.pattern)
                path = re.sub(r"<uuid:\w+>", str(uuid.uuid4()), path)
                yield path, pattern.name, pattern.callback.cls.permission_classes

    return list(walk(get_resolver().url_patterns))


def test_every_participant_route_answers_403_account_unverified(marie):
    participant_paths = [
        (path, name) for path, name, perms in view_routes() if IsParticipant in perms
    ]
    # The walk must really find the routes, or the loop below would prove nothing.
    found = {name for _path, name in participant_paths}
    assert {"karaoke-events", "karaoke-playlist", "karaoke-duet-inbox"} <= found

    for path, name in participant_paths:
        response = marie.get(path)
        assert response.status_code == 403, name
        assert response.json()["code"] == "account_unverified", name


def test_only_me_and_the_verification_routes_use_the_looser_permission():
    looser = {name for _path, name, perms in view_routes() if IsSignedIn in perms}

    assert looser == {"karaoke-me", "karaoke-verification", "karaoke-verification-confirm"}


# --- logs -------------------------------------------------------------------


def test_neither_the_code_nor_the_address_is_logged(marie, mailoutbox, caplog):
    caplog.set_level(logging.DEBUG)

    send_code(marie)
    real = code_in(mailoutbox)
    confirm(marie, wrong_code(real))
    confirm(marie, real)

    assert ADDRESS not in caplog.text
    assert real not in caplog.text


def test_a_failed_send_logs_neither_the_code_nor_the_address(marie, monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    failing = FakeVerificationCodeSender(fail=True)
    monkeypatch.setattr(verification_composition, "verification_code_sender", lambda _c: failing)

    send_code(marie)

    assert ADDRESS not in caplog.text


# --- the admin --------------------------------------------------------------


def admin_url(participant_id):
    return reverse("karaoke-admin-verification", args=[participant_id])


def test_an_admin_validates_an_account_without_a_code(admin, marie, marie_body):
    response = admin.post(admin_url(marie_body["participant_id"]))

    assert response.status_code == 204
    assert marie.get(reverse("karaoke-me")).json()["is_verified"] is True
    assert marie.get(reverse("karaoke-events")).status_code == 200


def test_validating_an_account_twice_answers_204_both_times(admin, marie_body):
    url = admin_url(marie_body["participant_id"])

    assert admin.post(url).status_code == 204
    assert admin.post(url).status_code == 204


def test_the_admin_route_answers_404_to_anyone_who_is_not_an_admin(marie, marie_body):
    assert marie.post(admin_url(marie_body["participant_id"])).status_code == 404
    assert SecureAPIClient().post(admin_url(marie_body["participant_id"])).status_code == 404


def test_validating_an_unknown_account_answers_404(admin):
    assert admin.post(admin_url(uuid.uuid4())).status_code == 404


def test_the_admin_list_and_detail_say_who_is_not_verified(admin, marie_body):
    listed = admin.get(reverse("karaoke-admin-users")).json()["results"]
    detail = admin.get(reverse("karaoke-admin-user", args=[marie_body["participant_id"]])).json()

    assert {row["pseudo"]: row["is_verified"] for row in listed} == {
        "admin": True,
        "marie": False,
    }
    assert detail["is_verified"] is False


def test_the_admin_list_can_be_narrowed_to_the_accounts_not_yet_verified(admin, marie_body):
    response = admin.get(reverse("karaoke-admin-users"), {"status": "unverified"})

    assert response.status_code == 200
    assert [row["pseudo"] for row in response.json()["results"]] == ["marie"]
    assert response.json()["count"] == 1
