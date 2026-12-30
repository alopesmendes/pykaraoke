"""Take the admin role away from a participant, by pseudo.

The tokens they hold stop working at once: the version goes up and the refresh tokens are
blacklisted. They sign in again and get tokens without the admin role.
"""

from application.karaoke.commands.accounts.demote_admin_command import DemoteAdminCommand
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.security.token_issuer import TokenIssuer
from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound


class DemoteAdminUseCase:
    def __init__(self, participants: ParticipantRepository, issuer: TokenIssuer):
        self._participants = participants
        self._issuer = issuer

    def execute(self, command: DemoteAdminCommand) -> None:
        found = self._participants.find_by_pseudo(command.pseudo)
        if found is None:
            raise ParticipantNotFound(command.pseudo)
        person, _password_hash = found
        if person.role is not ParticipantRole.ADMIN:
            return
        self._participants.revoke_staff(command.pseudo)
        self._participants.bump_token_version(person.id)
        self._issuer.revoke_all(person.id)
