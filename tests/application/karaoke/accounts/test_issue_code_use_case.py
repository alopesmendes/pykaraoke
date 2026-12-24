import uuid
from datetime import UTC, datetime, timedelta

import pytest

from application.karaoke.commands.accounts.issue_code_command import IssueCodeCommand
from application.karaoke.use_cases.accounts import issue_code_use_case
from application.karaoke.use_cases.accounts.issue_code_use_case import IssueCodeUseCase
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.entities.verification_code_entity import VerificationCode
from domain.karaoke.exceptions.participant_exceptions import (
    InvalidEmail,
    InvalidPhoneNumber,
    ParticipantNotFound,
)
from domain.karaoke.exceptions.verification_exceptions import (
    AlreadyVerified,
    ChannelUnavailable,
    CodeTooSoon,
    NoResendLeft,
    SiteLimitReached,
)

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)
EMAIL = VerificationChannel.EMAIL
SMS = VerificationChannel.SMS
EMAIL_CONTACT = "marie@example.com"
SMS_CONTACT = "06 12 34 56 78"


@pytest.fixture(autouse=True)
def fixed_code(monkeypatch):
    monkeypatch.setattr(issue_code_use_case, "new_code", lambda: "123456")


@pytest.fixture
def marie(participants):
    person = Participant(id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=NOW)
    participants.add_with_password(person, "hash")
    return person


def issue(
    participants,
    codes,
    hasher,
    person,
    *,
    channel=EMAIL,
    contact=EMAIL_CONTACT,
    now=NOW,
    channels=(EMAIL, SMS),
):
    return IssueCodeUseCase(participants, codes, hasher, channels).execute(
        IssueCodeCommand(participant_id=person.id, channel=channel, contact=contact, now=now)
    )


def seed(codes, channel, count, sent_at):
    for _ in range(count):
        codes.add(
            VerificationCode(
                participant_id=uuid.uuid4(),
                channel=channel,
                code_hash="h",
                sent_at=sent_at,
                failed_tries=0,
            )
        )


def test_issue_stores_only_the_hash_and_returns_the_code_once(marie, participants, codes, hasher):
    result = issue(participants, codes, hasher, marie)

    assert result.code == "123456"
    assert result.expires_at == NOW + timedelta(minutes=10)
    assert result.resend_at == NOW + timedelta(seconds=60)
    assert result.resends_left == 3
    [stored] = codes.rows
    assert stored.code_hash == "hashed:123456"
    assert stored.sent_at == NOW


def test_issuing_locks_the_participant_before_counting_their_codes(
    marie, participants, codes, hasher
):
    issue(participants, codes, hasher, marie)

    assert participants.locked == [marie.id]


@pytest.mark.parametrize(
    ("channel", "typed", "ready_to_send"),
    [(EMAIL, EMAIL_CONTACT, EMAIL_CONTACT), (SMS, SMS_CONTACT, "+33612345678")],
)
def test_issue_returns_the_contact_ready_to_send_to(
    marie, participants, codes, hasher, channel, typed, ready_to_send
):
    result = issue(participants, codes, hasher, marie, channel=channel, contact=typed)

    assert result.contact == ready_to_send


def test_three_resends_are_allowed_and_the_fourth_is_refused(marie, participants, codes, hasher):
    for minutes in range(4):
        issue(participants, codes, hasher, marie, now=NOW + timedelta(minutes=minutes))

    with pytest.raises(NoResendLeft):
        issue(participants, codes, hasher, marie, now=NOW + timedelta(minutes=4))


def test_used_up_resends_stay_used_after_a_day_and_on_another_channel(
    marie, participants, codes, hasher
):
    for minutes in range(4):
        issue(participants, codes, hasher, marie, now=NOW + timedelta(minutes=minutes))

    with pytest.raises(NoResendLeft):
        issue(
            participants,
            codes,
            hasher,
            marie,
            channel=SMS,
            contact=SMS_CONTACT,
            now=NOW + timedelta(days=2),
        )


def test_a_code_sent_less_than_a_minute_ago_is_refused_with_the_time_to_wait(
    marie, participants, codes, hasher
):
    issue(participants, codes, hasher, marie, now=NOW)

    with pytest.raises(CodeTooSoon) as refused:
        issue(participants, codes, hasher, marie, now=NOW + timedelta(seconds=59))

    assert refused.value.retry_at == NOW + timedelta(seconds=60)


def test_a_code_exactly_a_minute_later_is_allowed(marie, participants, codes, hasher):
    issue(participants, codes, hasher, marie, now=NOW)
    issue(participants, codes, hasher, marie, now=NOW + timedelta(seconds=60))

    assert len(codes.rows) == 2


def test_a_verified_account_gets_no_code(participants, codes, hasher):
    ana = Participant(
        id=uuid.uuid4(), fullname="Ana Curie", pseudo="ana", created_at=NOW, verified_at=NOW
    )
    participants.add_with_password(ana, "hash")

    with pytest.raises(AlreadyVerified):
        issue(participants, codes, hasher, ana)
    assert codes.rows == []


def test_an_unknown_participant_is_refused(participants, codes, hasher):
    ghost = Participant(id=uuid.uuid4(), fullname="Nobody", pseudo="ghost", created_at=NOW)

    with pytest.raises(ParticipantNotFound):
        issue(participants, codes, hasher, ghost)


@pytest.mark.parametrize(
    ("channel", "contact", "refusal"),
    [(EMAIL, "marie", InvalidEmail), (SMS, "+81 90 1234 5678", InvalidPhoneNumber)],
)
def test_a_bad_contact_is_refused_and_nothing_is_stored(
    marie, participants, codes, hasher, channel, contact, refusal
):
    with pytest.raises(refusal):
        issue(participants, codes, hasher, marie, channel=channel, contact=contact)
    assert codes.rows == []


@pytest.mark.parametrize(
    ("channel", "contact", "limit"),
    [(EMAIL, EMAIL_CONTACT, 100), (SMS, SMS_CONTACT, 20)],
)
def test_the_site_limit_of_the_day_stops_the_next_code(
    marie, participants, codes, hasher, channel, contact, limit
):
    seed(codes, channel, limit, NOW - timedelta(hours=1))

    with pytest.raises(SiteLimitReached):
        issue(participants, codes, hasher, marie, channel=channel, contact=contact)


def test_codes_older_than_a_day_do_not_count_towards_the_site_limit(
    marie, participants, codes, hasher
):
    seed(codes, SMS, 20, NOW - timedelta(hours=25))

    issue(participants, codes, hasher, marie, channel=SMS, contact=SMS_CONTACT)

    assert len(codes.rows) == 21


def test_a_channel_that_is_off_is_refused_before_anything_is_saved(
    participants, codes, hasher, marie
):
    with pytest.raises(ChannelUnavailable):
        issue(participants, codes, hasher, marie, channels=())

    assert codes.list_for(marie.id) == []


def test_only_the_listed_channels_are_open(participants, codes, hasher, marie):
    with pytest.raises(ChannelUnavailable):
        issue(
            participants, codes, hasher, marie, channel=SMS, contact=SMS_CONTACT, channels=(EMAIL,)
        )

    assert issue(participants, codes, hasher, marie, channels=(EMAIL,)).channel is EMAIL
