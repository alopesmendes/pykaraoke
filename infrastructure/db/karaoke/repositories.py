import uuid
from collections.abc import Iterable
from datetime import datetime

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.db.models.functions import Lower

from application.karaoke.interfaces import (
    BanRepository,
    EventRepository,
    ParticipantRepository,
    ParticipationRepository,
)
from domain.karaoke.entities import Ban, Event, Intent, Participant, Participation, Placement
from domain.karaoke.exceptions import AlreadyBanned, AlreadySignedUp, PseudoTaken
from infrastructure.db.karaoke.models import (
    BanModel,
    EventModel,
    ParticipantModel,
    ParticipationModel,
)


class DjangoParticipantRepository(ParticipantRepository):
    @classmethod
    def add_with_password(cls, participant: Participant, password_hash: str) -> None:
        try:
            with transaction.atomic():
                # The auth user holds the password, so Django's own field stores the hash.
                get_user_model().objects.create(
                    username=str(participant.id),
                    password=password_hash,
                )
                ParticipantModel.objects.create(
                    id=participant.id,
                    fullname=participant.fullname,
                    pseudo=participant.pseudo,
                    created_at=participant.created_at,
                )
        except IntegrityError as exc:
            if "unique_pseudo_ci" not in str(exc):
                raise
            raise PseudoTaken(participant.pseudo) from exc

    @classmethod
    def find_by_pseudo(cls, pseudo: str) -> tuple[Participant, str] | None:
        person = (
            ParticipantModel.objects.alias(pseudo_lower=Lower("pseudo"))
            .filter(pseudo_lower=pseudo.lower())
            .first()
        )
        if person is None:
            return None
        user = get_user_model().objects.get(username=str(person.id))
        return (
            Participant(
                id=person.id,
                fullname=person.fullname,
                pseudo=person.pseudo,
                created_at=person.created_at,
            ),
            user.password,
        )

    @classmethod
    def get_many(cls, participant_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Participant]:
        people = ParticipantModel.objects.filter(id__in=list(participant_ids))
        return {
            person.id: Participant(
                id=person.id,
                fullname=person.fullname,
                pseudo=person.pseudo,
                created_at=person.created_at,
            )
            for person in people
        }

    @classmethod
    def grant_staff(cls, pseudo: str) -> bool:
        """Set the admin flag on the auth user. Return False if no participant has this pseudo."""
        person = ParticipantModel.objects.filter(pseudo__iexact=pseudo).first()
        if person is None:
            return False
        get_user_model().objects.filter(username=str(person.id)).update(is_staff=True)
        return True


def _event_to_entity(row: EventModel) -> Event:
    return Event(
        id=row.id,
        title=row.title,
        place=row.place,
        starts_at=row.starts_at,
        capacity=row.capacity,
        signup_deadline=row.signup_deadline,
    )


class DjangoEventRepository(EventRepository):
    @classmethod
    def delete(cls, event_id: uuid.UUID) -> None:
        EventModel.objects.filter(id=event_id).delete()

    @classmethod
    def lock(cls, event_id: uuid.UUID) -> None:
        # Evaluated to force the row lock. Needs the surrounding transaction.atomic().
        list(EventModel.objects.select_for_update().filter(id=event_id))

    @classmethod
    def add(cls, event: Event) -> None:
        EventModel.objects.create(
            id=event.id,
            title=event.title,
            place=event.place,
            starts_at=event.starts_at,
            capacity=event.capacity,
            signup_deadline=event.signup_deadline,
        )

    @classmethod
    def get(cls, event_id: uuid.UUID) -> Event | None:
        row = EventModel.objects.filter(id=event_id).first()
        return None if row is None else _event_to_entity(row)

    @classmethod
    def list_all(cls) -> list[Event]:
        return [_event_to_entity(row) for row in EventModel.objects.all()]

    @classmethod
    def get_many(cls, event_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Event]:
        rows = EventModel.objects.filter(id__in=list(event_ids))
        return {row.id: _event_to_entity(row) for row in rows}


def _participation_to_entity(row: ParticipationModel) -> Participation:
    return Participation(
        id=row.id,
        event_id=row.event_id,
        participant_id=row.participant_id,
        intent=Intent(row.intent),
        placement=Placement(row.placement),
        invites=row.invites,
        signed_up_at=row.signed_up_at,
    )


def _participation_fields(participation: Participation) -> dict:
    return {
        "event_id": participation.event_id,
        "participant_id": participation.participant_id,
        "intent": participation.intent.value,
        "placement": participation.placement.value,
        "invites": participation.invites,
        "signed_up_at": participation.signed_up_at,
    }


class DjangoParticipationRepository(ParticipationRepository):
    @classmethod
    def add(cls, participation: Participation) -> None:
        # The unique (event, participant) pair is the only unique rule on this row. A
        # violation here means a concurrent duplicate sign-up.
        try:
            with transaction.atomic():
                ParticipationModel.objects.create(
                    id=participation.id, **_participation_fields(participation)
                )
        except IntegrityError as exc:
            raise AlreadySignedUp(str(participation.event_id)) from exc

    @classmethod
    def delete_for_event(cls, event_id: uuid.UUID) -> None:
        ParticipationModel.objects.filter(event_id=event_id).delete()

    @classmethod
    def update(cls, participation: Participation) -> None:
        ParticipationModel.objects.filter(id=participation.id).update(
            **_participation_fields(participation)
        )

    @classmethod
    def get(cls, event_id: uuid.UUID, participant_id: uuid.UUID) -> Participation | None:
        row = ParticipationModel.objects.filter(
            event_id=event_id, participant_id=participant_id
        ).first()
        return None if row is None else _participation_to_entity(row)

    @classmethod
    def list_for_event(cls, event_id: uuid.UUID) -> list[Participation]:
        rows = ParticipationModel.objects.filter(event_id=event_id).order_by("signed_up_at")
        return [_participation_to_entity(row) for row in rows]

    @classmethod
    def list_for_participant(cls, participant_id: uuid.UUID) -> list[Participation]:
        rows = ParticipationModel.objects.filter(participant_id=participant_id).order_by(
            "signed_up_at"
        )
        return [_participation_to_entity(row) for row in rows]

    @classmethod
    def last_before(cls, participant_id: uuid.UUID, starts_at: datetime) -> Participation | None:
        row = (
            ParticipationModel.objects.filter(
                participant_id=participant_id, event__starts_at__lt=starts_at
            )
            .order_by("-event__starts_at")
            .first()
        )
        return None if row is None else _participation_to_entity(row)


class DjangoBanRepository(BanRepository):
    @classmethod
    def add(cls, ban: Ban) -> None:
        try:
            with transaction.atomic():
                BanModel.objects.create(
                    participant_id=ban.participant_id,
                    event_id=ban.event_id,
                    created_at=ban.created_at,
                )
        except IntegrityError as exc:
            # The two conditional unique rules are the only ones on this row.
            raise AlreadyBanned(str(ban.participant_id)) from exc

    @classmethod
    def remove(cls, participant_id: uuid.UUID, event_id: uuid.UUID | None) -> bool:
        deleted, _ = BanModel.objects.filter(
            participant_id=participant_id, event_id=event_id
        ).delete()
        return deleted > 0

    @classmethod
    def is_globally_banned(cls, participant_id: uuid.UUID) -> bool:
        return BanModel.objects.filter(participant_id=participant_id, event__isnull=True).exists()

    @classmethod
    def is_banned_from(cls, participant_id: uuid.UUID, event_id: uuid.UUID) -> bool:
        return BanModel.objects.filter(
            Q(event__isnull=True) | Q(event_id=event_id),
            participant_id=participant_id,
        ).exists()

    @classmethod
    def delete_for_event(cls, event_id: uuid.UUID) -> None:
        BanModel.objects.filter(event_id=event_id).delete()
