import uuid
from collections.abc import Iterable
from datetime import datetime

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import Exists, F, OuterRef, Q, QuerySet
from django.db.models.functions import Lower

from adapters.outbound.db.karaoke.mappers.participant_mapper import to_participant_entity
from adapters.outbound.db.karaoke.models.ban_model import BanModel
from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.models.participation_model import ParticipationModel
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from domain.karaoke.entities.participant_entity import Participant, ParticipantRole
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.entities.reset_limit_state_entity import ResetLimitState
from domain.karaoke.exceptions.participant_exceptions import PseudoTaken
from domain.karaoke.rules.user_rules import UserStatusFilter


class ParticipantRepositoryImpl(ParticipantRepository):
    def lock(self, participant_id: uuid.UUID) -> None:
        # Evaluated to force the row lock. Needs the surrounding transaction.atomic().
        list(ParticipantModel.objects.select_for_update().filter(id=participant_id))

    def add_with_password(self, participant: Participant, password_hash: str) -> None:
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
            if "unique_user_pseudo_ci" not in str(exc):
                raise
            raise PseudoTaken(participant.pseudo) from exc

    def add_guest(self, participant: Participant) -> None:
        try:
            with transaction.atomic():
                # A guest signs in with the pseudo only. The account has no usable password, so
                # the password sign-in always refuses it, and the token still has a user to name.
                user = get_user_model().objects.create(username=str(participant.id))
                user.set_unusable_password()
                user.save(update_fields=["password"])
                ParticipantModel.objects.create(
                    id=participant.id,
                    fullname=participant.fullname,
                    pseudo=participant.pseudo,
                    created_at=participant.created_at,
                    verified_at=participant.verified_at,
                    role=ParticipantRole.GUEST.value,
                )
        except IntegrityError as exc:
            if "unique_guest_pseudo_ci" not in str(exc):
                raise
            raise PseudoTaken(participant.pseudo) from exc

    def find_by_pseudo(self, pseudo: str) -> tuple[Participant, str] | None:
        person = (
            _users().alias(pseudo_lower=Lower("pseudo")).filter(pseudo_lower=pseudo.lower()).first()
        )
        if person is None:
            return None
        user = get_user_model().objects.get(username=str(person.id))
        return (
            to_participant_entity(person),
            user.password,
        )

    def find_guest_by_pseudo(self, pseudo: str) -> Participant | None:
        person = (
            ParticipantModel.objects.alias(pseudo_lower=Lower("pseudo"))
            .filter(role=ParticipantRole.GUEST.value, pseudo_lower=pseudo.lower())
            .first()
        )
        return None if person is None else to_participant_entity(person)

    def list_guests(self) -> list[Participant]:
        people = ParticipantModel.objects.filter(role=ParticipantRole.GUEST.value).order_by(
            "created_at", "id"
        )
        return [to_participant_entity(person) for person in people]

    def get_many(self, participant_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Participant]:
        people = ParticipantModel.objects.filter(id__in=list(participant_ids))
        return {person.id: to_participant_entity(person) for person in people}

    def grant_staff(self, pseudo: str) -> bool:
        """Set the admin flag on the auth user. Return False if no participant has this pseudo."""
        person = _users().filter(pseudo__iexact=pseudo).first()
        if person is None:
            return False
        get_user_model().objects.filter(username=str(person.id)).update(is_staff=True)
        ParticipantModel.objects.filter(id=person.id).update(role=ParticipantRole.ADMIN.value)
        return True

    def revoke_staff(self, pseudo: str) -> bool:
        person = _users().filter(pseudo__iexact=pseudo).first()
        if person is None:
            return False
        get_user_model().objects.filter(username=str(person.id)).update(is_staff=False)
        ParticipantModel.objects.filter(id=person.id).update(role=ParticipantRole.PARTICIPANT.value)
        return True

    def set_password_hash(self, participant_id: uuid.UUID, password_hash: str) -> None:
        # The password lives on the auth user, as at sign-up.
        get_user_model().objects.filter(username=str(participant_id)).update(password=password_hash)

    def save_reset_limit(self, participant_id: uuid.UUID, limit: ResetLimitState) -> None:
        ParticipantModel.objects.filter(id=participant_id).update(
            reset_last_requested_at=limit.last_requested_at,
            reset_window_started_at=limit.window_started_at,
            reset_window_count=limit.count,
        )

    def bump_token_version(self, participant_id: uuid.UUID) -> None:
        ParticipantModel.objects.filter(id=participant_id).update(
            token_version=F("token_version") + 1
        )

    def get_token_state(self, participant_id: uuid.UUID) -> tuple[ParticipantRole, int] | None:
        row = (
            ParticipantModel.objects.filter(id=participant_id)
            .values_list("role", "token_version")
            .first()
        )
        if row is None:
            return None
        role, token_version = row
        return ParticipantRole(role), token_version

    def list_page(
        self,
        *,
        status: UserStatusFilter | None,
        event_id: uuid.UUID | None,
        search: str,
        role: ParticipantRole | None,
        limit: int,
        offset: int,
    ) -> list[Participant]:
        people = _filtered(status, event_id, search, role).order_by("-created_at", "id")
        return [to_participant_entity(row) for row in people[offset : offset + limit]]

    def count(
        self,
        *,
        status: UserStatusFilter | None,
        event_id: uuid.UUID | None,
        search: str,
        role: ParticipantRole | None,
    ) -> int:
        return _filtered(status, event_id, search, role).count()

    def mark_verified(self, participant_id: uuid.UUID, verified_at: datetime) -> None:
        # The filter keeps the first date: a second call finds no row to update.
        ParticipantModel.objects.filter(id=participant_id, verified_at__isnull=True).update(
            verified_at=verified_at
        )

    def is_staff(self, participant_id: uuid.UUID) -> bool:
        return get_user_model().objects.filter(username=str(participant_id), is_staff=True).exists()

    def delete(self, participant_id: uuid.UUID) -> None:
        # Participations, bans, songs and duet requests point at the participant with
        # on_delete=CASCADE, so the database removes them in the same transaction.
        with transaction.atomic():
            ParticipantModel.objects.filter(id=participant_id).delete()
            get_user_model().objects.filter(username=str(participant_id)).delete()


def _users() -> QuerySet[ParticipantModel]:
    """Everyone who signs in with a password. Guests are left out."""
    return ParticipantModel.objects.exclude(role=ParticipantRole.GUEST.value)


def _filtered(
    status: UserStatusFilter | None,
    event_id: uuid.UUID | None,
    search: str,
    role: ParticipantRole | None,
) -> QuerySet[ParticipantModel]:
    """The SQL twin of `matches_status`, plus the search and the role. Keep the two in step."""
    people = ParticipantModel.objects.all()
    if search:
        people = people.filter(Q(pseudo__icontains=search) | Q(fullname__icontains=search))
    if role is not None:
        people = people.filter(role=role.value)
    if status is None:
        return people

    bans = BanModel.objects.filter(participant=OuterRef("pk"))
    if status is UserStatusFilter.GLOBALLY_BANNED:
        return people.filter(Exists(bans.filter(event__isnull=True)))
    if status is UserStatusFilter.UNVERIFIED:
        return people.filter(verified_at__isnull=True)
    if event_id is None:
        return people.none()
    if status is UserStatusFilter.BANNED_FROM_EVENT:
        return people.filter(Exists(bans.filter(Q(event__isnull=True) | Q(event_id=event_id))))

    here = ParticipationModel.objects.filter(participant=OuterRef("pk"), event_id=event_id)
    if status is UserStatusFilter.GOING:
        here = here.filter(intent=Intent.GOING, placement=Placement.ACCEPTED)
    elif status is UserStatusFilter.WAITING:
        here = here.filter(intent=Intent.GOING, placement=Placement.WAITING)
    else:
        here = here.filter(intent=Intent.NOT_GOING)
    return people.filter(Exists(here))
