from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models.functions import Lower

from application.karaoke.interfaces import ParticipantRepository
from domain.karaoke.entities import Participant
from domain.karaoke.exceptions import PseudoTaken
from infrastructure.db.karaoke.models import ParticipantModel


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
