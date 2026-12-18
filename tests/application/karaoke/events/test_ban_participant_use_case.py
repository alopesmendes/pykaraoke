import uuid
from datetime import timedelta

import pytest

from application.karaoke.commands.events.ban_participant_command import BanParticipantCommand
from application.karaoke.queries.events.check_global_ban_query import CheckGlobalBanQuery
from application.karaoke.use_cases.events.ban_participant_use_case import BanParticipantUseCase
from application.karaoke.use_cases.events.check_global_ban_use_case import CheckGlobalBanUseCase
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.exceptions.ban_exceptions import AlreadyBanned
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import AFTER_DEADLINE, BEFORE_DEADLINE, START
from tests.fakes.security.fake_token_issuer import FakeTokenIssuer


def test_global_ban_revokes_the_refresh_tokens_of_the_banned_person(
    events, participations, bans, songs, duets
):
    who = uuid.uuid4()
    issuer_for_ban = FakeTokenIssuer()

    BanParticipantUseCase(events, participations, bans, issuer_for_ban, songs, duets).execute(
        BanParticipantCommand(participant_id=who, event_id=None, now=BEFORE_DEADLINE)
    )

    assert issuer_for_ban.revoked == [who]


def test_global_ban_frees_the_seat_and_promotes_the_next_waiting_person(
    events, participations, bans, songs, duets
):
    event = add_big_event(events, capacity=2)
    first, _ = join_event(events, participations, bans, event, invites=0, now=AFTER_DEADLINE)
    second, _ = join_event(events, participations, bans, event, invites=1, now=AFTER_DEADLINE)
    assert participations.get(event.id, second).placement is Placement.WAITING

    BanParticipantUseCase(events, participations, bans, FakeTokenIssuer(), songs, duets).execute(
        BanParticipantCommand(participant_id=first, event_id=None, now=AFTER_DEADLINE)
    )

    assert participations.get(event.id, first).placement is Placement.REFUSED
    assert participations.get(event.id, second).placement is Placement.ACCEPTED


def test_global_ban_removes_the_person_from_every_upcoming_event(
    events, participations, bans, songs, duets
):
    soon = add_big_event(events, starts_at=START)
    later = add_big_event(events, starts_at=START + timedelta(days=7))
    who, _ = join_event(events, participations, bans, soon, now=BEFORE_DEADLINE)
    join_event(events, participations, bans, later, now=BEFORE_DEADLINE, who=who)

    BanParticipantUseCase(events, participations, bans, FakeTokenIssuer(), songs, duets).execute(
        BanParticipantCommand(participant_id=who, event_id=None, now=BEFORE_DEADLINE)
    )

    for event in (soon, later):
        row = participations.get(event.id, who)
        assert (row.intent, row.placement) == (Intent.NOT_GOING, Placement.REFUSED)


def test_is_globally_banned_reports_only_global_bans(events, participations, bans, songs, duets):
    global_one = uuid.uuid4()
    event_one = uuid.uuid4()
    event = add_big_event(events)
    BanParticipantUseCase(events, participations, bans, FakeTokenIssuer(), songs, duets).execute(
        BanParticipantCommand(participant_id=global_one, event_id=None, now=BEFORE_DEADLINE)
    )
    BanParticipantUseCase(events, participations, bans, FakeTokenIssuer(), songs, duets).execute(
        BanParticipantCommand(participant_id=event_one, event_id=event.id, now=BEFORE_DEADLINE)
    )

    assert (
        CheckGlobalBanUseCase(bans).execute(CheckGlobalBanQuery(participant_id=global_one)) is True
    )
    assert (
        CheckGlobalBanUseCase(bans).execute(CheckGlobalBanQuery(participant_id=event_one)) is False
    )


def test_per_event_ban_removes_the_seat_in_that_event_only(
    events, participations, bans, songs, duets
):
    banned_from = add_big_event(events, starts_at=START)
    other = add_big_event(events, starts_at=START + timedelta(days=7))
    who, _ = join_event(events, participations, bans, banned_from, now=BEFORE_DEADLINE)
    join_event(events, participations, bans, other, now=BEFORE_DEADLINE, who=who)

    BanParticipantUseCase(events, participations, bans, FakeTokenIssuer(), songs, duets).execute(
        BanParticipantCommand(participant_id=who, event_id=banned_from.id, now=BEFORE_DEADLINE)
    )

    assert participations.get(banned_from.id, who).placement is Placement.REFUSED
    assert participations.get(other.id, who).placement is Placement.WAITING


def test_banning_the_same_scope_twice_is_refused(events, participations, bans, songs, duets):
    who = uuid.uuid4()
    kwargs = {"participant_id": who, "event_id": None, "now": BEFORE_DEADLINE}
    BanParticipantUseCase(events, participations, bans, FakeTokenIssuer(), songs, duets).execute(
        BanParticipantCommand(**kwargs)
    )

    with pytest.raises(AlreadyBanned):
        BanParticipantUseCase(
            events, participations, bans, FakeTokenIssuer(), songs, duets
        ).execute(BanParticipantCommand(**kwargs))
