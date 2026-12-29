"""A database outage answers 503 JSON, not Django's HTML 500 page (#61).

The sign-in route is public, so no database fixture is needed: the outage is simulated where the
view calls the use case, which raises the error a dropped connection raises.
"""

from unittest import mock

from django.db import OperationalError
from django.test import Client
from django.urls import reverse


def test_database_outage_answers_503_json_with_retry_after(client: Client) -> None:
    with mock.patch(
        "pykaraoke.composition.accounts_composition.sign_in",
        side_effect=OperationalError("connection to server refused"),
    ):
        response = client.post(
            reverse("auth-sign-in"),
            {"pseudo": "ana", "password": "x"},
            content_type="application/json",
            secure=True,
        )

    assert response.status_code == 503
    assert response["Content-Type"].startswith("application/json")
    assert response["Retry-After"] == "30"
    assert response["Cache-Control"] == "no-store"
    assert response.json()["code"] == "service_unavailable"
    assert "detail" in response.json()


def test_other_errors_are_not_turned_into_503(client: Client) -> None:
    with mock.patch(
        "pykaraoke.composition.accounts_composition.sign_in",
        side_effect=RuntimeError("a bug, not an outage"),
    ):
        try:
            response = client.post(
                reverse("auth-sign-in"),
                {"pseudo": "ana", "password": "x"},
                content_type="application/json",
                secure=True,
            )
        except RuntimeError:
            # The test client re-raises unhandled exceptions: that is the behaviour we want.
            return
    assert response.status_code == 500
