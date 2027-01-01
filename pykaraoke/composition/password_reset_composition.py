"""Wiring of the password reset: a person asks, the admin decides, the link sets a new password."""

from django.conf import settings
from django.db import transaction

from application.karaoke.commands.accounts.accept_password_reset_command import (
    AcceptPasswordResetCommand,
)
from application.karaoke.commands.accounts.confirm_password_reset_command import (
    ConfirmPasswordResetCommand,
)
from application.karaoke.commands.accounts.refuse_password_reset_command import (
    RefusePasswordResetCommand,
)
from application.karaoke.commands.accounts.request_password_reset_command import (
    RequestPasswordResetCommand,
)
from application.karaoke.results.accounts.pending_reset_request_result import (
    PendingResetRequestResult,
)
from application.karaoke.use_cases.accounts.accept_password_reset_use_case import (
    AcceptPasswordResetUseCase,
)
from application.karaoke.use_cases.accounts.confirm_password_reset_use_case import (
    ConfirmPasswordResetUseCase,
)
from application.karaoke.use_cases.accounts.list_pending_reset_requests_use_case import (
    ListPendingResetRequestsUseCase,
)
from application.karaoke.use_cases.accounts.refuse_password_reset_use_case import (
    RefusePasswordResetUseCase,
)
from application.karaoke.use_cases.accounts.request_password_reset_use_case import (
    RequestPasswordResetUseCase,
)
from pykaraoke.composition.adapter_factories import (
    ban_repository,
    participant_repository,
    password_hasher,
    password_reset_link_sender,
    password_reset_request_repository,
    password_reset_token_repository,
    token_issuer,
)


def request_password_reset(command: RequestPasswordResetCommand) -> None:
    # The transaction lets the use case lock the participant row, so two requests cannot race.
    with transaction.atomic():
        RequestPasswordResetUseCase(
            participant_repository(), ban_repository(), password_reset_request_repository()
        ).execute(command)


def list_pending_reset_requests() -> list[PendingResetRequestResult]:
    return ListPendingResetRequestsUseCase(
        password_reset_request_repository(), participant_repository()
    ).execute()


def accept_password_reset(command: AcceptPasswordResetCommand) -> None:
    # The send stays outside a transaction, as for verification codes: no lock while waiting.
    AcceptPasswordResetUseCase(
        password_reset_request_repository(),
        password_reset_token_repository(),
        password_reset_link_sender(),
        f"{settings.FRONTEND_ORIGIN.rstrip('/')}/reset-password.html",
    ).execute(command)


def refuse_password_reset(command: RefusePasswordResetCommand) -> None:
    RefusePasswordResetUseCase(password_reset_request_repository()).execute(command)


def confirm_password_reset(command: ConfirmPasswordResetCommand) -> None:
    # The password, the sessions and the link change together, or not at all.
    with transaction.atomic():
        ConfirmPasswordResetUseCase(
            password_reset_token_repository(),
            participant_repository(),
            password_hasher(),
            token_issuer(),
        ).execute(command)
