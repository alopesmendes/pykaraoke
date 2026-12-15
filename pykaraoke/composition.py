import uuid
from datetime import datetime

from django.db import transaction

from application.karaoke import services
from application.karaoke.interfaces import TokenPair
from domain.karaoke.entities import Event, Participation, Placement
from infrastructure.db.karaoke.repositories import (
    DjangoBanRepository,
    DjangoEventRepository,
    DjangoParticipantRepository,
    DjangoParticipationRepository,
)
from infrastructure.security.hasher import DjangoPasswordHasher
from infrastructure.security.tokens import SimpleJwtTokenIssuer


def sign_up(*, fullname: str, pseudo: str, password: str) -> services.SignUpResult:
    return services.sign_up(
        DjangoParticipantRepository(),
        DjangoPasswordHasher(),
        SimpleJwtTokenIssuer(),
        fullname=fullname,
        pseudo=pseudo,
        password=password,
    )


def sign_in(*, pseudo: str, password: str) -> TokenPair:
    return services.sign_in(
        DjangoParticipantRepository(),
        DjangoPasswordHasher(),
        SimpleJwtTokenIssuer(),
        DjangoBanRepository(),
        pseudo=pseudo,
        password=password,
    )


# Events and participation. Views call these, never the repositories directly.


def _events() -> DjangoEventRepository:
    return DjangoEventRepository()


def _participations() -> DjangoParticipationRepository:
    return DjangoParticipationRepository()


def _participants() -> DjangoParticipantRepository:
    return DjangoParticipantRepository()


def _bans() -> DjangoBanRepository:
    return DjangoBanRepository()


def create_event(**fields) -> Event:
    return services.create_event(_events(), **fields)


def list_all_events(*, now: datetime):
    return services.list_all_events(_events(), now=now)


def list_open_events(*, now: datetime) -> list[Event]:
    return services.list_open_events(_events(), now=now)


def get_open_event(*, event_id: uuid.UUID, now: datetime) -> Event:
    return services.get_open_event(_events(), event_id=event_id, now=now)


@transaction.atomic
def sign_up_to_event(**fields) -> Participation:
    return services.sign_up_to_event(_events(), _participations(), _bans(), **fields)


def get_own_participation(**fields) -> Participation:
    return services.get_own_participation(_events(), _participations(), **fields)


@transaction.atomic
def update_participation(**fields) -> Participation:
    return services.update_participation(_events(), _participations(), _bans(), **fields)


def delete_event(**fields) -> None:
    return services.delete_event(_events(), _participations(), _bans(), **fields)


def ban_participant(**fields):
    return services.ban_participant(
        _events(), _participations(), _bans(), SimpleJwtTokenIssuer(), **fields
    )


def unban_participant(**fields) -> None:
    return services.unban_participant(_bans(), **fields)


def is_globally_banned(participant_id: uuid.UUID) -> bool:
    return services.is_globally_banned(_bans(), participant_id)


def override_placement(*, placement: Placement, **fields) -> Participation:
    return services.override_placement(_events(), _participations(), placement=placement, **fields)


def list_event_roster(*, event_id: uuid.UUID):
    return services.list_event_roster(
        _events(), _participations(), _participants(), event_id=event_id
    )


def participant_history(*, participant_id: uuid.UUID):
    return services.participant_history(_events(), _participations(), participant_id=participant_id)
