import base64
import json
import uuid
from datetime import UTC, datetime

import pytest
from django.core.management import call_command
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.repositories.participant_repository_impl import (
    ParticipantRepositoryImpl,
)
from domain.karaoke.entities.participant_entity import Participant, ParticipantRole

pytestmark = pytest.mark.django_db

PASSWORD = "Karaoke-night-1"
SIGN_UP = {"fullname": "Marie Curie", "pseudo": "marie", "password": PASSWORD}
ADMIN_ROUTE = "karaoke-admin-users"
ME_ROUTE = "karaoke-me"


class SecureAPIClient(APIClient):
    def generic(self, method, path, data="", content_type="application/octet-stream", **extra):
        extra.setdefault("secure", True)
        return super().generic(method, path, data, content_type, **extra)


def signed_in_as(token: str) -> SecureAPIClient:
    client = SecureAPIClient()
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    return client


def sign_up() -> dict:
    response = SecureAPIClient().post(reverse("auth-sign-up"), SIGN_UP, format="json")
    assert response.status_code == 201
    return response.json()


def sign_in() -> dict:
    response = SecureAPIClient().post(
        reverse("auth-sign-in"), {"pseudo": "marie", "password": PASSWORD}, format="json"
    )
    assert response.status_code == 200
    return response.json()


def promote_to_admin() -> None:
    call_command("make_admin", "marie")


def refresh(refresh_token: str):
    return SecureAPIClient().post(
        reverse("karaoke-token-refresh"), {"refresh": refresh_token}, format="json"
    )


def with_role_edited(token: str, role: str) -> str:
    """Change the role claim without re-signing: the signature no longer matches."""
    header, payload, signature = token.split(".")
    padded = payload + "=" * (-len(payload) % 4)
    claims = json.loads(base64.urlsafe_b64decode(padded))
    claims["role"] = role
    edited = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    return ".".join([header, edited, signature])


def test_sign_in_puts_current_role_in_token():
    sign_up()
    assert AccessToken(sign_in()["access_token"])["role"] == "participant"

    promote_to_admin()

    assert AccessToken(sign_in()["access_token"])["role"] == "admin"


def test_role_change_rejects_existing_access_and_refresh_tokens():
    tokens = sign_up()

    promote_to_admin()

    assert signed_in_as(tokens["access_token"]).get(reverse(ME_ROUTE)).status_code == 401
    assert refresh(tokens["refresh_token"]).status_code == 401


def test_refresh_is_rejected_when_token_predates_role_change():
    tokens = sign_up()
    promote_to_admin()

    assert refresh(tokens["refresh_token"]).status_code == 401

    fresh = sign_in()
    assert refresh(fresh["refresh_token"]).status_code == 200


def test_admin_route_is_refused_when_role_claim_or_token_version_is_stale():
    tokens = sign_up()
    promote_to_admin()
    admin_token = sign_in()["access_token"]
    ParticipantRepositoryImpl().bump_token_version(uuid.UUID(AccessToken(admin_token)["sub"]))

    response = signed_in_as(admin_token).get(reverse(ADMIN_ROUTE))

    assert response.status_code == 401
    assert signed_in_as(tokens["access_token"]).get(reverse(ADMIN_ROUTE)).status_code == 401


def test_token_is_rejected_when_role_claim_is_edited():
    participant_token = sign_up()["access_token"]
    forged = with_role_edited(participant_token, "admin")

    response = signed_in_as(forged).get(reverse(ADMIN_ROUTE))

    assert response.status_code == 404


def test_role_is_ignored_when_sent_in_body_or_url():
    sign_up_response = SecureAPIClient().post(
        reverse("auth-sign-up") + "?role=admin",
        {**SIGN_UP, "role": "admin"},
        format="json",
    )
    assert sign_up_response.status_code == 201

    token = sign_up_response.json()["access_token"]
    assert AccessToken(token)["role"] == "participant"

    sign_in_response = SecureAPIClient().post(
        reverse("auth-sign-in") + "?role=admin",
        {"pseudo": "marie", "password": PASSWORD, "role": "admin"},
        format="json",
    )
    assert AccessToken(sign_in_response.json()["access_token"])["role"] == "participant"


def test_promoted_user_gets_admin_routes_only_after_signing_in_again():
    old_token = sign_up()["access_token"]
    promote_to_admin()

    assert signed_in_as(old_token).get(reverse(ADMIN_ROUTE)).status_code == 401

    new_token = sign_in()["access_token"]
    assert signed_in_as(new_token).get(reverse(ADMIN_ROUTE)).status_code == 200


def test_demoted_user_is_refused_on_old_token():
    sign_up()
    promote_to_admin()
    admin_token = sign_in()["access_token"]
    assert signed_in_as(admin_token).get(reverse(ADMIN_ROUTE)).status_code == 200

    call_command("demote_admin", "marie")

    assert signed_in_as(admin_token).get(reverse(ADMIN_ROUTE)).status_code == 401
    assert signed_in_as(sign_in()["access_token"]).get(reverse(ADMIN_ROUTE)).status_code == 401


def test_make_admin_picks_user_when_guest_shares_pseudo():
    sign_up()
    ParticipantRepositoryImpl().add_guest(
        Participant(
            id=uuid.uuid4(),
            fullname="Marie Guest",
            pseudo="marie",
            created_at=datetime.now(UTC),
            role=ParticipantRole.GUEST,
        )
    )

    call_command("make_admin", "marie")

    admin_token = sign_in()["access_token"]
    assert signed_in_as(admin_token).get(reverse(ADMIN_ROUTE)).status_code == 200
    assert ParticipantModel.objects.filter(pseudo="marie", role="guest").count() == 1
