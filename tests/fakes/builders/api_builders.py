"""Shared setup for the API tests."""

import uuid

from django.urls import reverse
from django.utils import timezone
from rest_framework.test import APIClient

from adapters.outbound.db.karaoke.repositories.participant_repository_impl import (
    ParticipantRepositoryImpl,
)


def verify(participant_id: str | uuid.UUID) -> None:
    """Mark an account verified, as the right code or an admin would.

    A new account is not verified, and every participant route refuses it. The API tests sign
    people up through the real route, then call this, so they can reach the routes they test.
    """
    ParticipantRepositoryImpl().mark_verified(uuid.UUID(str(participant_id)), timezone.now())


def promote_to_admin(pseudo: str, password: str) -> dict:
    """Give the admin role and return tokens issued after it.

    Tokens issued before a role change are refused, so a test that promotes an account must
    replace the tokens it signed up with. Returns the sign-in response.
    """
    ParticipantRepositoryImpl().grant_staff(pseudo)
    response = APIClient().post(
        reverse("auth-sign-in"),
        {"pseudo": pseudo, "password": password},
        format="json",
        secure=True,
    )
    assert response.status_code == 200
    return response.json()
