"""Give a participant the admin role, by pseudo. An admin is also a verified account.

A role change ends every token the participant already holds: the version goes up and the
refresh tokens are blacklisted. They sign in again to get tokens with the new role.
"""

from application.karaoke.commands.accounts.make_admin_command import MakeAdminCommand
from application.karaoke.commands.accounts.validate_account_command import ValidateAccountCommand
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.security.token_issuer import TokenIssuer
from application.karaoke.use_cases.accounts.validate_account_use_case import ValidateAccountUseCase
from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound


class MakeAdminUseCase:
    def __init__(self, participants: ParticipantRepository, issuer: TokenIssuer):
        self._participants = participants
        self._issuer = issuer
        self._validate_account = ValidateAccountUseCase(participants)

    def execute(self, command: MakeAdminCommand) -> None:
        found = self._participants.find_by_pseudo(command.pseudo)
        # A guest is never promoted, even when the pseudo matches.
        if found is None or found[0].role is ParticipantRole.GUEST:
            raise ParticipantNotFound(command.pseudo)
        person, _password_hash = found
        # The admin flag is restored even when the role already says admin, in case the two drifted.
        self._participants.grant_staff(command.pseudo)
        if person.role is not ParticipantRole.ADMIN:
            self._participants.bump_token_version(person.id)
            self._issuer.revoke_all(person.id)
        self._validate_account.execute(
            ValidateAccountCommand(participant_id=person.id, now=command.now)
        )
