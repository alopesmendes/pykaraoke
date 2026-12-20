"""Admin deletes a user, for good."""

from application.karaoke.commands.users.delete_user_command import DeleteUserCommand
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.security.token_issuer import TokenIssuer
from domain.karaoke.exceptions.participant_exceptions import UserNotFound
from domain.karaoke.rules.user_rules import check_can_delete


class DeleteUserUseCase:
    def __init__(self, participants: ParticipantRepository, issuer: TokenIssuer):
        self._participants = participants
        self._issuer = issuer

    def execute(self, command: DeleteUserCommand) -> None:
        """Refuse the caller and any admin. Revoke refresh tokens, then remove the user.

        Their seats are freed. Nobody on a waiting list is promoted for it.
        """
        if command.participant_id not in self._participants.get_many([command.participant_id]):
            raise UserNotFound(str(command.participant_id))
        check_can_delete(
            target_id=command.participant_id,
            caller_id=command.caller_id,
            target_is_staff=self._participants.is_staff(command.participant_id),
        )
        self._issuer.revoke_all(command.participant_id)
        self._participants.delete(command.participant_id)
