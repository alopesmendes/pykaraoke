import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.urls import reverse
from rest_framework.test import APIClient

from domain.karaoke.entities.participant_entity import FULLNAME_MAX_LENGTH, PSEUDO_MAX_LENGTH
from domain.karaoke.rules.account_rules import PASSWORD_MIN_LENGTH

pytestmark = pytest.mark.django_db

PASSWORD = "Karaoke-night-1"
SIGN_UP = {"fullname": "Marie Curie", "pseudo": "marie", "password": PASSWORD}


@pytest.fixture
def api():
    return APIClient()


def post(api, name, payload):
    return api.post(reverse(name), payload, format="json", secure=True)


def test_sign_up_returns_tokens_and_no_recovery_code(api):
    response = post(api, "auth-sign-up", SIGN_UP)

    body = response.json()
    assert response.status_code == 201
    assert body["access_token"]
    assert body["refresh_token"]
    assert "recovery_code" not in body
    assert response["Cache-Control"] == "no-store"


def test_sign_up_response_never_contains_the_fullname_or_password(api):
    response = post(api, "auth-sign-up", SIGN_UP).content.decode()

    assert "Marie Curie" not in response
    assert PASSWORD not in response


def test_sign_up_stores_a_hash_of_the_password_not_the_password(api):
    post(api, "auth-sign-up", SIGN_UP)

    stored = get_user_model().objects.get().password

    assert stored != PASSWORD
    assert check_password(PASSWORD, stored)


@pytest.mark.parametrize(
    "payload",
    [
        {**SIGN_UP, "fullname": "a" * (FULLNAME_MAX_LENGTH + 1)},
        {**SIGN_UP, "pseudo": "a" * (PSEUDO_MAX_LENGTH + 1)},
        {**SIGN_UP, "password": "a" * (PASSWORD_MIN_LENGTH - 1)},
        {**SIGN_UP, "password": "karaoke-night-1"},
        {**SIGN_UP, "password": "Karaoke1nights"},
        {"fullname": "Marie Curie", "pseudo": "marie"},
        {**SIGN_UP, "fullname": "  "},
        {**SIGN_UP, "password": ""},
    ],
)
def test_sign_up_rejects_invalid_input(api, payload):
    assert post(api, "auth-sign-up", payload).status_code == 400


def test_sign_up_rejects_a_pseudo_differing_only_by_case(api):
    post(api, "auth-sign-up", {**SIGN_UP, "pseudo": "Marie"})

    response = post(api, "auth-sign-up", {**SIGN_UP, "fullname": "Other", "pseudo": "marie"})

    assert response.status_code == 409


def test_sign_in_with_the_right_password_returns_tokens(api):
    post(api, "auth-sign-up", SIGN_UP)

    response = post(api, "auth-sign-in", {"pseudo": "Marie", "password": PASSWORD})

    assert response.status_code == 200
    assert response.json().keys() == {"access_token", "refresh_token"}


def test_sign_in_keeps_spaces_in_the_password(api):
    spaced = "  Spaced-out 1  "
    post(api, "auth-sign-up", {**SIGN_UP, "password": spaced})

    response = post(api, "auth-sign-in", {"pseudo": "marie", "password": spaced})

    assert response.status_code == 200


def test_sign_in_is_case_sensitive_on_the_password(api):
    post(api, "auth-sign-up", SIGN_UP)

    response = post(api, "auth-sign-in", {"pseudo": "marie", "password": PASSWORD.upper()})

    assert response.status_code == 401


def test_unknown_pseudo_and_wrong_password_get_the_same_answer(api):
    post(api, "auth-sign-up", SIGN_UP)

    wrong_password = post(api, "auth-sign-in", {"pseudo": "marie", "password": "wrong-password"})
    unknown = post(api, "auth-sign-in", {"pseudo": "nobody", "password": "wrong-password"})

    assert wrong_password.status_code == unknown.status_code == 401
    assert wrong_password.json() == unknown.json()
