import uuid

import pytest

from application.karaoke.commands.accounts.sign_up_command import SignUpCommand
from application.karaoke.commands.events.sign_up_to_event_command import SignUpToEventCommand
from application.karaoke.use_cases.accounts.sign_up_use_case import SignUpUseCase
from application.karaoke.use_cases.events.sign_up_to_event_use_case import SignUpToEventUseCase
from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.exceptions.event_exceptions import EventClosed, EventNotFound
from domain.karaoke.exceptions.participant_exceptions import InvalidParticipantData, PseudoTaken
from domain.karaoke.rules.account_rules import PASSWORD_MAX_LENGTH, PASSWORD_MIN_LENGTH
from tests.fakes.builders.account_builders import PASSWORD, SIGNED_UP_AT
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import AFTER_DEADLINE, AFTER_START, BEFORE_DEADLINE


def test_sign_up_before_the_deadline_stays_waiting_until_placed(events, participations, bans):
    event = add_big_event(events, capacity=5)

    _, p = join_event(events, participations, bans, event, invites=2, now=BEFORE_DEADLINE)

    assert p.placement is Placement.WAITING
    assert p.intent is Intent.GOING
    assert p.invites == 2


def test_sign_up_after_the_deadline_takes_a_place_when_it_fits(events, participations, bans):
    event = add_big_event(events, capacity=5)

    _, p = join_event(events, participations, bans, event, invites=2, now=AFTER_DEADLINE)

    assert p.placement is Placement.ACCEPTED


def test_sign_up_after_the_deadline_waits_when_it_does_not_fit(events, participations, bans):
    event = add_big_event(events, capacity=2)

    _, p = join_event(events, participations, bans, event, invites=2, now=AFTER_DEADLINE)

    assert p.placement is Placement.WAITING


def test_sign_up_to_a_closed_event_is_refused(events, participations, bans):
    event = add_big_event(events)

    with pytest.raises(EventClosed):
        join_event(events, participations, bans, event, now=AFTER_START)


def test_sign_up_to_an_unknown_event_is_not_found(events, participations, bans):
    with pytest.raises(EventNotFound):
        SignUpToEventUseCase(events, participations, bans).execute(
            SignUpToEventCommand(
                event_id=uuid.uuid4(), participant_id=uuid.uuid4(), invites=0, now=BEFORE_DEADLINE
            )
        )


def test_sign_up_stamps_the_participant_with_the_time_of_the_command(participants, hasher, issuer):
    result = SignUpUseCase(participants, hasher, issuer).execute(
        SignUpCommand(fullname="Marie Curie", pseudo="marie", password=PASSWORD, now=SIGNED_UP_AT)
    )

    assert result.participant.created_at == SIGNED_UP_AT


def test_sign_up_stores_the_hash_not_the_password(participants, hasher, issuer):
    SignUpUseCase(participants, hasher, issuer).execute(
        SignUpCommand(fullname="Marie Curie", pseudo="marie", password=PASSWORD, now=SIGNED_UP_AT)
    )

    assert participants.hashes["marie"] == f"hashed:{PASSWORD}"
    assert participants.hashes["marie"] != PASSWORD


@pytest.mark.parametrize(
    "password", ["karaoke-night-1", "KARAOKE-NIGHT-1", "Karaoke-night", "Karaoke1nights"]
)
def test_sign_up_rejects_a_password_missing_a_character_kind(
    participants, hasher, issuer, password
):
    with pytest.raises(InvalidParticipantData):
        SignUpUseCase(participants, hasher, issuer).execute(
            SignUpCommand(
                fullname="Marie Curie", pseudo="marie", password=password, now=SIGNED_UP_AT
            )
        )

    assert participants.participants == {}


def test_sign_up_returns_tokens_for_the_new_participant(participants, hasher, issuer):
    result = SignUpUseCase(participants, hasher, issuer).execute(
        SignUpCommand(fullname="Marie Curie", pseudo="marie", password=PASSWORD, now=SIGNED_UP_AT)
    )

    assert result.tokens == issuer.issue(result.participant.id)


def test_sign_up_rejects_a_pseudo_differing_only_by_case(participants, hasher, issuer):
    SignUpUseCase(participants, hasher, issuer).execute(
        SignUpCommand(fullname="Marie Curie", pseudo="Marie", password=PASSWORD, now=SIGNED_UP_AT)
    )

    with pytest.raises(PseudoTaken):
        SignUpUseCase(participants, hasher, issuer).execute(
            SignUpCommand(fullname="Other", pseudo="marie", password=PASSWORD, now=SIGNED_UP_AT)
        )


@pytest.mark.parametrize(
    "password", ["a" * (PASSWORD_MIN_LENGTH - 1), "a" * (PASSWORD_MAX_LENGTH + 1)]
)
def test_sign_up_rejects_a_password_outside_the_limits(participants, hasher, issuer, password):
    with pytest.raises(InvalidParticipantData):
        SignUpUseCase(participants, hasher, issuer).execute(
            SignUpCommand(
                fullname="Marie Curie", pseudo="marie", password=password, now=SIGNED_UP_AT
            )
        )

    assert participants.participants == {}


def test_sign_up_never_creates_a_guest(participants, hasher, issuer):
    result = SignUpUseCase(participants, hasher, issuer).execute(
        SignUpCommand(
            fullname="Marie Curie",
            pseudo="marie",
            password=PASSWORD,
            now=SIGNED_UP_AT,
        )
    )

    assert result.participant.role is ParticipantRole.PARTICIPANT
    assert participants.find_guest_by_pseudo("marie") is None
    assert participants.list_guests() == []
