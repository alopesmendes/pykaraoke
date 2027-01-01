import uuid

import pytest

from application.karaoke.commands.accounts.guest_sign_in_command import GuestSignInCommand
from application.karaoke.use_cases.accounts.guest_sign_in_use_case import GuestSignInUseCase
from domain.karaoke.entities.participant_entity import Participant, ParticipantRole
from domain.karaoke.exceptions.participant_exceptions import GuestNotFound
from tests.fakes.builders.playlist_builders import START, add_person
from tests.fakes.builders.user_builders import ban


def add_guest(participants, pseudo: str) -> uuid.UUID:
    guest = Participant(
        id=uuid.uuid4(),
        fullname=pseudo.title(),
        pseudo=pseudo,
        created_at=START,
        role=ParticipantRole.GUEST,
    )
    participants.add_guest(guest)
    return guest.id


def sign_in(participants, issuer, bans, pseudo):
    return GuestSignInUseCase(participants, issuer, bans).execute(GuestSignInCommand(pseudo=pseudo))


def test_guest_sign_in_returns_token_pair(participants, issuer, bans):
    guest_id = add_guest(participants, "sakura")

    tokens = sign_in(participants, issuer, bans, "SAKURA")

    assert tokens.access_token == f"access_token:{guest_id}"
    assert tokens.refresh_token == f"refresh_token:{guest_id}"


def test_guest_sign_in_ignores_users(participants, issuer, bans):
    add_person(participants, "marie")

    with pytest.raises(GuestNotFound):
        sign_in(participants, issuer, bans, "marie")


def test_guest_sign_in_fails_when_no_guest_has_the_pseudo(participants, issuer, bans):
    with pytest.raises(GuestNotFound):
        sign_in(participants, issuer, bans, "nobody")


def test_banned_guest_gets_the_same_refusal_as_an_unknown_pseudo(participants, issuer, bans):
    guest_id = add_guest(participants, "sakura")
    ban(bans, guest_id)

    with pytest.raises(GuestNotFound):
        sign_in(participants, issuer, bans, "sakura")
