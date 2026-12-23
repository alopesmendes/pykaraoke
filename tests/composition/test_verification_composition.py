"""The wiring with a real database and the console mail backend (pytest-django swaps it for a
local outbox). Tests that must see a real commit use transaction=True."""

import uuid
from datetime import UTC, datetime

import pytest
from django.db import connection

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.models.verification_code_model import VerificationCodeModel
from application.karaoke.commands.accounts.confirm_code_command import ConfirmCodeCommand
from application.karaoke.commands.accounts.issue_code_command import IssueCodeCommand
from application.karaoke.commands.accounts.validate_account_command import ValidateAccountCommand
from application.karaoke.ports.gateways.verification_code_sender import VerificationCodeSender
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.exceptions.participant_exceptions import InvalidValidationCode
from domain.karaoke.exceptions.verification_exceptions import ChannelUnavailable, CodeNotSent
from pykaraoke.composition import verification_composition
from pykaraoke.composition.verification_composition import (
    confirm_code,
    issue_code,
    validate_account,
)
from tests.fakes.gateways.fake_verification_code_sender import FakeVerificationCodeSender

EMAIL = VerificationChannel.EMAIL
ADDRESS = "marie@example.com"


@pytest.fixture(autouse=True)
def email_on_with_the_console_backend(settings):
    # DEBUG on and no Brevo key (pyproject blanks them): the factory picks the Django mail sender.
    settings.DEBUG = True


@pytest.fixture
def marie():
    return ParticipantModel.objects.create(
        id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=datetime.now(UTC)
    )


def issue(person, language="fr"):
    command = IssueCodeCommand(
        participant_id=person.id, channel=EMAIL, contact=ADDRESS, now=datetime.now(UTC)
    )
    return issue_code(command, language)


def confirm(person, code):
    confirm_code(ConfirmCodeCommand(participant_id=person.id, code=code, now=datetime.now(UTC)))


def other_than(code):
    return "000000" if code != "000000" else "111111"


@pytest.mark.django_db
def test_issue_code_emails_the_code_and_stores_only_its_hash(marie, mailoutbox):
    issued = issue(marie)

    [mail] = mailoutbox
    assert mail.to == [ADDRESS]
    assert issued.code in mail.body
    [row] = VerificationCodeModel.objects.all()
    assert issued.code not in row.code_hash
    assert ADDRESS not in row.code_hash


@pytest.mark.django_db
def test_issue_code_sends_in_the_language_asked(marie, mailoutbox):
    issue(marie, language="ja")

    assert "認証コード" in mailoutbox[0].subject


@pytest.mark.django_db
def test_a_channel_that_is_off_is_refused_before_anything_is_saved(marie, settings, mailoutbox):
    settings.DEBUG = False
    settings.BREVO_API_KEY = ""
    settings.EMAIL_FROM = ""

    with pytest.raises(ChannelUnavailable):
        issue(marie)

    assert VerificationCodeModel.objects.count() == 0
    assert mailoutbox == []


@pytest.mark.django_db
def test_sms_is_refused_for_now(marie):
    command = IssueCodeCommand(
        participant_id=marie.id,
        channel=VerificationChannel.SMS,
        contact="06 12 34 56 78",
        now=datetime.now(UTC),
    )

    with pytest.raises(ChannelUnavailable):
        issue_code(command, "fr")

    assert VerificationCodeModel.objects.count() == 0


@pytest.mark.django_db
def test_a_failed_send_raises_but_the_code_stays_counted(marie, monkeypatch):
    failing = FakeVerificationCodeSender(fail=True)
    monkeypatch.setattr(verification_composition, "verification_code_sender", lambda _c: failing)

    with pytest.raises(CodeNotSent):
        issue(marie)

    assert VerificationCodeModel.objects.count() == 1


class RecordingSender(VerificationCodeSender):
    """Notes, at the moment of sending, whether a transaction is open and what is saved."""

    def __init__(self):
        self.in_transaction: list[bool] = []
        self.rows_saved: list[int] = []

    def send(self, contact: str, code: str, language: str) -> None:
        self.in_transaction.append(connection.in_atomic_block)
        self.rows_saved.append(VerificationCodeModel.objects.count())


@pytest.mark.django_db(transaction=True)
def test_the_code_is_sent_after_its_row_is_committed(marie, monkeypatch):
    recorder = RecordingSender()
    monkeypatch.setattr(verification_composition, "verification_code_sender", lambda _c: recorder)

    issue(marie)

    assert recorder.in_transaction == [False]
    assert recorder.rows_saved == [1]


@pytest.mark.django_db(transaction=True)
def test_a_wrong_try_survives_the_refused_request(marie):
    issued = issue(marie)

    with pytest.raises(InvalidValidationCode):
        confirm(marie, other_than(issued.code))

    assert VerificationCodeModel.objects.get().failed_tries == 1


@pytest.mark.django_db
def test_the_right_code_verifies_the_account(marie):
    issued = issue(marie)

    confirm(marie, issued.code)

    marie.refresh_from_db()
    assert marie.verified_at is not None


@pytest.mark.django_db
def test_an_admin_validates_an_account_without_a_code(marie):
    validate_account(ValidateAccountCommand(participant_id=marie.id, now=datetime.now(UTC)))

    marie.refresh_from_db()
    assert marie.verified_at is not None
