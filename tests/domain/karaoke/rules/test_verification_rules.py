import uuid
from datetime import UTC, datetime, timedelta

import pytest

from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.entities.verification_code_entity import VerificationCode
from domain.karaoke.exceptions.participant_exceptions import (
    InvalidEmail,
    InvalidPhoneNumber,
    InvalidValidationCode,
)
from domain.karaoke.rules.verification_rules import (
    check_code_format,
    check_email,
    is_expired,
    new_code,
    normalise_phone_number,
    resends_left,
)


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


@pytest.mark.parametrize("code", ["000000", "123456", "907314"])
def test_check_code_format_accepts_six_digits(code: str) -> None:
    check_code_format(code)


@pytest.mark.parametrize(
    "code",
    ["", "12345", "1234567", "12 456", "12a456", "123456\n", "١٢٣٤٥٦"],
)
def test_check_code_format_refuses_anything_else(code: str) -> None:
    with pytest.raises(InvalidValidationCode):
        check_code_format(code)


def test_new_code_is_always_six_digits():
    for _ in range(200):
        check_code_format(new_code())


@pytest.mark.parametrize(
    ("age", "expired"),
    [
        (timedelta(minutes=9, seconds=59), False),
        (timedelta(minutes=10), True),
        (timedelta(minutes=11), True),
    ],
    ids=["a second before", "exactly ten minutes", "later"],
)
def test_is_expired_counts_ten_minutes_from_sending(age, expired):
    sent_at = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)
    sent = VerificationCode(
        participant_id=uuid.uuid4(),
        channel=VerificationChannel.EMAIL,
        code_hash="h",
        sent_at=sent_at,
    )

    assert is_expired(sent, sent_at + age) is expired


@pytest.mark.parametrize(
    ("codes_sent", "left"),
    [(0, 3), (1, 3), (2, 2), (3, 1), (4, 0), (5, 0)],
    ids=["none yet", "first code", "one re-send used", "two used", "none left", "never negative"],
)
def test_resends_left_does_not_count_the_first_code_as_a_resend(codes_sent, left):
    assert resends_left(codes_sent) == left
