import uuid
from collections.abc import Iterable

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models.functions import Lower

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from domain.karaoke.entities.participant_entity import Participant
from domain.karaoke.exceptions.participant_exceptions import PseudoTaken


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
