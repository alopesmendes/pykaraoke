"""Create a verification code for a participant, once the limits allow it."""

from collections.abc import Collection

from application.karaoke.commands.accounts.issue_code_command import IssueCodeCommand
from application.karaoke.ports.repositories.participant_repository import ParticipantRepository
from application.karaoke.ports.repositories.verification_code_repository import (
    VerificationCodeRepository,
)
from application.karaoke.ports.security.password_hasher import PasswordHasher
from application.karaoke.results.accounts.issued_code_result import IssuedCode
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.entities.verification_code_entity import VerificationCode
from domain.karaoke.exceptions.participant_exceptions import ParticipantNotFound
from domain.karaoke.exceptions.verification_exceptions import AlreadyVerified, ChannelUnavailable
from domain.karaoke.rules.verification_rules import (
    CODE_LIFETIME,
    RESEND_WAIT,
    SITE_WINDOW,
    check_can_issue,
    check_email,
    new_code,
    normalise_phone_number,
    resends_left,
)


class IssueCodeUseCase:
    def __init__(
        self,
        participants: ParticipantRepository,
        codes: VerificationCodeRepository,
        hasher: PasswordHasher,
        channels: Collection[VerificationChannel],
    ):
        self._participants = participants
        self._codes = codes
        self._hasher = hasher
        self._channels = channels

    def execute(self, command: IssueCodeCommand) -> IssuedCode:
        # A channel that is off is refused before anything is saved, so no re-send is used up.
        if command.channel not in self._channels:
            raise ChannelUnavailable()
        # Before counting the codes: two requests for one account then count one after the other,
        # so the cap of four codes holds.
        self._participants.lock(command.participant_id)
        person = self._participants.get_many([command.participant_id]).get(command.participant_id)
        if person is None:
            raise ParticipantNotFound(str(command.participant_id))
        if person.verified_at is not None:
            raise AlreadyVerified()
        contact = _normalise_contact(command.channel, command.contact)

        issued = self._codes.list_for(command.participant_id)
        sent_today = self._codes.count_sent_since(command.channel, command.now - SITE_WINDOW)
        check_can_issue(issued, channel=command.channel, now=command.now, sent_today=sent_today)

        code = new_code()
        self._codes.add(
            VerificationCode(
                participant_id=command.participant_id,
                channel=command.channel,
                code_hash=self._hasher.hash(code),
                sent_at=command.now,
                failed_tries=0,
            )
        )
        return IssuedCode(
            code=code,
            contact=contact,
            channel=command.channel,
            expires_at=command.now + CODE_LIFETIME,
            resend_at=command.now + RESEND_WAIT,
            resends_left=resends_left(len(issued) + 1),
        )


def _normalise_contact(channel: VerificationChannel, contact: str) -> str:
    if channel is VerificationChannel.EMAIL:
        check_email(contact)
        return contact
    return normalise_phone_number(contact)
