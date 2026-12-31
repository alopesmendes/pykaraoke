import uuid
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit

import pytest
from application.karaoke.commands.accounts.confirm_password_reset_command import (
    ConfirmPasswordResetCommand,
)
from application.karaoke.use_cases.accounts.confirm_password_reset_use_case import (
    ConfirmPasswordResetUseCase,
)

from application.karaoke.commands.accounts.accept_password_reset_command import (
    AcceptPasswordResetCommand,
)
from application.karaoke.commands.accounts.request_password_reset_command import (
    RequestPasswordResetCommand,
)
from application.karaoke.use_cases.accounts.accept_password_reset_use_case import (
    AcceptPasswordResetUseCase,
)
from application.karaoke.use_cases.accounts.request_password_reset_use_case import (
    RequestPasswordResetUseCase,
)
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.entities.password_reset_token_entity import PasswordResetToken
from domain.karaoke.exceptions.participant_exceptions import InvalidParticipantData
from domain.karaoke.exceptions.password_reset_exceptions import InvalidResetLink
from domain.karaoke.rules.password_reset_rules import (
    RESET_LIFETIME,
    RESET_WAIT,
    hash_reset_token,
)

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)
RESET_PAGE = "https://karaoke.example/reset-password.html"
OLD_PASSWORD = "Ancien-mot-de-passe-1"
NEW_PASSWORD = "Nouveau-mot-de-passe-2"


@pytest.fixture
def marie(participants, hasher):
    person = Participant(id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=NOW)
    participants.add_with_password(person, hasher.hash(OLD_PASSWORD))
    return person


@pytest.fixture
def use_case(reset_tokens, participants, hasher, issuer):
    return ConfirmPasswordResetUseCase(reset_tokens, participants, hasher, issuer)


def link_token(link_sender):
    return urlsplit(link_sender.sent[-1].link).fragment.removeprefix("token=")


def ask_and_accept(participants, bans, reset_requests, reset_tokens, link_sender, now):
    RequestPasswordResetUseCase(participants, bans, reset_requests).execute(
        RequestPasswordResetCommand(
            pseudo="marie", email="marie@example.com", language="fr", now=now
        )
    )
    AcceptPasswordResetUseCase(reset_requests, reset_tokens, link_sender, RESET_PAGE).execute(
        AcceptPasswordResetCommand(participant_id=_marie_id(participants), now=now)
    )
    return link_token(link_sender)


def _marie_id(participants):
    return participants.find_by_pseudo("marie")[0].id


@pytest.fixture
def token(participants, bans, reset_requests, reset_tokens, link_sender, marie):
    return ask_and_accept(participants, bans, reset_requests, reset_tokens, link_sender, NOW)


def confirm(token_value, password=NEW_PASSWORD, now=NOW):
    return ConfirmPasswordResetCommand(token=token_value, password=password, now=now)


def stored_hash(participants, pseudo="marie"):
    return participants.find_by_pseudo(pseudo)[1]


def test_a_valid_link_sets_the_new_password_and_signs_nobody_in(
    use_case, token, participants, hasher, marie
):
    result = use_case.execute(confirm(token, now=NOW + timedelta(minutes=5)))

    assert result is None
    assert hasher.verify(NEW_PASSWORD, stored_hash(participants))


def test_the_old_password_is_refused_after_the_reset(use_case, token, participants, hasher):
    use_case.execute(confirm(token))

    assert not hasher.verify(OLD_PASSWORD, stored_hash(participants))


def test_every_session_of_the_account_is_revoked(use_case, token, issuer, marie):
    use_case.execute(confirm(token))

    assert issuer.revoked == [marie.id]


def test_the_link_is_deleted_once_used(use_case, token, reset_tokens, marie):
    use_case.execute(confirm(token))

    assert reset_tokens.tokens_for(marie.id) == []


def test_a_used_link_is_refused_the_second_time(use_case, token, participants, hasher):
    use_case.execute(confirm(token))

    with pytest.raises(InvalidResetLink):
        use_case.execute(confirm(token, password="Troisieme-mot-3"))

    assert hasher.verify(NEW_PASSWORD, stored_hash(participants))


def test_an_unknown_link_is_refused_and_changes_nothing(
    use_case, token, participants, hasher, issuer
):
    with pytest.raises(InvalidResetLink):
        use_case.execute(confirm("not-a-real-token"))

    assert hasher.verify(OLD_PASSWORD, stored_hash(participants))
    assert issuer.revoked == []


def test_a_link_at_its_lifetime_is_refused(use_case, token, participants, hasher, issuer):
    with pytest.raises(InvalidResetLink):
        use_case.execute(confirm(token, now=NOW + RESET_LIFETIME))

    assert hasher.verify(OLD_PASSWORD, stored_hash(participants))
    assert issuer.revoked == []


def test_a_link_just_before_its_lifetime_still_works(use_case, token, participants, hasher):
    use_case.execute(confirm(token, now=NOW + RESET_LIFETIME - timedelta(seconds=1)))

    assert hasher.verify(NEW_PASSWORD, stored_hash(participants))


def test_an_earlier_link_is_refused_once_a_newer_one_is_accepted(
    use_case, token, participants, bans, reset_requests, reset_tokens, link_sender, hasher
):
    later = NOW + RESET_WAIT
    newer = ask_and_accept(participants, bans, reset_requests, reset_tokens, link_sender, later)

    with pytest.raises(InvalidResetLink):
        use_case.execute(confirm(token, now=later))

    use_case.execute(confirm(newer, now=later))
    assert hasher.verify(NEW_PASSWORD, stored_hash(participants))


def test_a_marked_used_link_is_refused(use_case, marie, reset_tokens, participants, hasher):
    reset_tokens.replace_for_participant(
        PasswordResetToken(
            participant_id=marie.id,
            token_hash=hash_reset_token("spent-token"),
            created_at=NOW,
            used_at=NOW,
        )
    )

    with pytest.raises(InvalidResetLink):
        use_case.execute(confirm("spent-token"))

    assert hasher.verify(OLD_PASSWORD, stored_hash(participants))


@pytest.mark.parametrize(
    "password",
    [
        "Court-1",  # too short
        "Trop-long-mot-de-passe-1234567",  # too long
        "minuscules-sans-majuscule-1",  # no uppercase
        "MAJUSCULES-SANS-MINUSCULE-1",  # no lowercase
        "Sans-chiffre-du-tout",  # no digit
        "Sans1speciauxCaractere",  # no special character
    ],
)
def test_a_password_that_breaks_the_sign_up_rules_is_refused_and_the_link_stays(
    use_case, token, participants, hasher, issuer, reset_tokens, marie, password
):
    with pytest.raises(InvalidParticipantData):
        use_case.execute(confirm(token, password=password))

    assert hasher.verify(OLD_PASSWORD, stored_hash(participants))
    assert issuer.revoked == []
    assert len(reset_tokens.tokens_for(marie.id)) == 1
