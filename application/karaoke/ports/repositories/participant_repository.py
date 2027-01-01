import uuid
from abc import ABC, abstractmethod
from collections.abc import Iterable
from datetime import datetime

from domain.karaoke.entities.participant_entity import Participant, ParticipantRole
from domain.karaoke.entities.reset_limit_state_entity import ResetLimitState
from domain.karaoke.rules.user_rules import UserStatusFilter


class ParticipantRepository(ABC):
    @abstractmethod
    def add_with_password(self, participant: Participant, password_hash: str) -> None:
        """Save the participant with its password hash, or neither.

        Raise PseudoTaken if the pseudo exists, whatever its case.
        """

    @abstractmethod
    def add_guest(self, participant: Participant) -> None:
        """Save a guest: the guest role, and an account with no usable password.

        Raise PseudoTaken if another guest has the pseudo, whatever its case.
        """

    @abstractmethod
    def find_by_pseudo(self, pseudo: str) -> tuple[Participant, str] | None:
        """Match a user's pseudo whatever its case. Guests are never matched.

        Return the participant and its stored password hash, or None.
        """

    @abstractmethod
    def find_guest_by_pseudo(self, pseudo: str) -> Participant | None:
        """Match a guest's pseudo whatever its case. Users are never matched."""

    @abstractmethod
    def list_guests(self) -> list[Participant]:
        """Return every guest."""

    @abstractmethod
    def get_many(self, participant_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Participant]:
        """Return the participants with these ids. Unknown ids are left out."""

    @abstractmethod
    def grant_staff(self, pseudo: str) -> bool:
        """Give the participant the admin role. Match the pseudo whatever its case.

        Return False if no participant has this pseudo.
        """

    @abstractmethod
    def revoke_staff(self, pseudo: str) -> bool:
        """Take the admin role away. Match the pseudo whatever its case.

        Return False if no participant has this pseudo.
        """

    @abstractmethod
    def save_reset_limit(self, participant_id: uuid.UUID, limit: ResetLimitState) -> None:
        """Store the account's reset counter. It holds no contact data."""

    @abstractmethod
    def set_password_hash(self, participant_id: uuid.UUID, password_hash: str) -> None:
        """Replace the account's stored password hash."""

    @abstractmethod
    def bump_token_version(self, participant_id: uuid.UUID) -> None:
        """Raise the token version by one, so every token issued before is refused."""

    @abstractmethod
    def get_token_state(self, participant_id: uuid.UUID) -> tuple[ParticipantRole, int] | None:
        """Return the role and token version stored now, or None if there is no such participant."""

    @abstractmethod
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
        """Return one page of participants, newest first, narrowed by `status`, `search` and `role`.

        `status` follows `matches_status` for the event `event_id`; `GLOBALLY_BANNED`, `UNVERIFIED`
        and None ignore the event. `search` is a case-insensitive "contains" on pseudo or fullname,
        and an empty string matches everyone. `role` is None for everyone.
        """

    @abstractmethod
    def count(
        self,
        *,
        status: UserStatusFilter | None,
        event_id: uuid.UUID | None,
        search: str,
        role: ParticipantRole | None,
    ) -> int:
        """Return how many participants `list_page` would find in total."""

    @abstractmethod
    def lock(self, participant_id: uuid.UUID) -> None:
        """Lock the participant until the surrounding transaction ends.

        Two requests for the same account then run one after the other, so a limit counted from
        their rows cannot be passed. Must run inside a transaction. A backend without row locks
        may do nothing.
        """

    @abstractmethod
    def mark_verified(self, participant_id: uuid.UUID, verified_at: datetime) -> None:
        """Set the verification date. An account already verified keeps its first date."""

    @abstractmethod
    def is_staff(self, participant_id: uuid.UUID) -> bool:
        """True if the participant has the admin role."""

    @abstractmethod
    def delete(self, participant_id: uuid.UUID) -> None:
        """Remove the participant, their sign-in account and everything that points at them.

        That is their participations, bans, songs and duet requests.
        """
