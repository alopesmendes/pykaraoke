import pytest

from domain.karaoke.exceptions.participant_exceptions import InvalidEmail, InvalidPhoneNumber
from domain.karaoke.rules.verification_rules import check_email, normalise_phone_number


@pytest.mark.parametrize("email", ["marie@example.com", "a.b+tag@sub.example.fr"])
def test_check_email_accepts_a_plain_address(email: str) -> None:
    check_email(email)


@pytest.mark.parametrize(
    "email",
    [
        "",
        "marie",
        "marie@",
        "@example.com",
        "marie@example",
        "marie @example.com",
        "marie@example.com\n",
        "a" * 250 + "@example.com",
    ],
)
def test_check_email_refuses_a_malformed_address(email: str) -> None:
    with pytest.raises(InvalidEmail):
        check_email(email)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("06 12 34 56 78", "+33612345678"),
        ("0612345678", "+33612345678"),
        ("07.12.34.56.78", "+33712345678"),
        ("+33 6 12 34 56 78", "+33612345678"),
        ("+33712345678", "+33712345678"),
    ],
)
def test_normalise_phone_number_accepts_a_french_mobile(raw: str, expected: str) -> None:
    assert normalise_phone_number(raw) == expected


@pytest.mark.parametrize(
    "raw",
    [
        "",
        "01 23 45 67 89",
        "0812345678",
        "+81 90 1234 5678",
        "06 12 34 56",
        "06 12 34 56 789",
        "06 ab cd ef gh",
    ],
)
def test_normalise_phone_number_refuses_anything_else(raw: str) -> None:
    with pytest.raises(InvalidPhoneNumber):
        normalise_phone_number(raw)
