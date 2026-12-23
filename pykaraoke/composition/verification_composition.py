"""Wiring of account verification: issue and send a code, confirm it, validate by an admin."""

from django.db import transaction

from application.karaoke.commands.accounts.confirm_code_command import ConfirmCodeCommand
from application.karaoke.commands.accounts.issue_code_command import IssueCodeCommand
from application.karaoke.commands.accounts.send_code_command import SendCodeCommand
from application.karaoke.commands.accounts.validate_account_command import ValidateAccountCommand
from application.karaoke.queries.accounts.check_account_verified_query import (
    CheckAccountVerifiedQuery,
)
from application.karaoke.queries.accounts.get_verification_status_query import (
    GetVerificationStatusQuery,
)
from application.karaoke.results.accounts.issued_code_result import IssuedCode
from application.karaoke.results.accounts.verification_status_result import VerificationStatus
from application.karaoke.use_cases.accounts.check_account_verified_use_case import (
    CheckAccountVerifiedUseCase,
)
from application.karaoke.use_cases.accounts.confirm_code_use_case import ConfirmCodeUseCase
from application.karaoke.use_cases.accounts.get_verification_status_use_case import (
    GetVerificationStatusUseCase,
)
from application.karaoke.use_cases.accounts.issue_code_use_case import IssueCodeUseCase
from application.karaoke.use_cases.accounts.send_code_use_case import SendCodeUseCase
from application.karaoke.use_cases.accounts.validate_account_use_case import ValidateAccountUseCase
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.exceptions.verification_exceptions import ChannelUnavailable
from pykaraoke.composition import adapter_factories
from pykaraoke.composition.adapter_factories import (
    participant_repository,
    password_hasher,
    verification_code_repository,
    verification_code_sender,
)


def issue_code(command: IssueCodeCommand, language: str) -> IssuedCode:
    """Save a new code, then send it once the row is committed.

    The send stays outside the transaction, so a slow provider holds no database lock. If it
    fails, the row stays: a timeout may have delivered the code, and the limits count it.
    """
    # A channel that is off is refused before anything is saved, so no re-send is used up.
    sender = verification_code_sender(command.channel)
    if sender is None:
        raise ChannelUnavailable()
    # The transaction is what lets the use case lock the participant row.
    with transaction.atomic():
        issued = IssueCodeUseCase(
            participant_repository(), verification_code_repository(), password_hasher()
        ).execute(command)
    SendCodeUseCase(sender).execute(
        SendCodeCommand(contact=issued.contact, code=issued.code, language=language)
    )
    return issued


# No transaction.atomic here, on purpose. A wrong try is counted, then the use case raises to
# refuse the request. Inside a transaction, that raise would roll the count back, and the limit
# of five tries would never be reached.
def confirm_code(command: ConfirmCodeCommand) -> None:
    ConfirmCodeUseCase(
        participant_repository(), verification_code_repository(), password_hasher()
    ).execute(command)


def validate_account(command: ValidateAccountCommand) -> None:
    ValidateAccountUseCase(participant_repository()).execute(command)


def get_verification_status(query: GetVerificationStatusQuery) -> VerificationStatus:
    return GetVerificationStatusUseCase(
        participant_repository(), verification_code_repository()
    ).execute(query)


def available_channels() -> list[VerificationChannel]:
    """The channels a person may pick. Email only for now, with keys or while developing."""
    return adapter_factories.available_channels()


def is_verified(query: CheckAccountVerifiedQuery) -> bool:
    """Asked on every participant request, so unverified accounts reach only verification."""
    return CheckAccountVerifiedUseCase(participant_repository()).execute(query)
