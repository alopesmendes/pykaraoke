"""Wiring of the account use cases."""

from django.db import transaction

from application.karaoke.commands.accounts.demote_admin_command import DemoteAdminCommand
from application.karaoke.commands.accounts.guest_sign_in_command import GuestSignInCommand
from application.karaoke.commands.accounts.make_admin_command import MakeAdminCommand
from application.karaoke.commands.accounts.sign_in_command import SignInCommand
from application.karaoke.commands.accounts.sign_up_command import SignUpCommand
from application.karaoke.ports.security.token_issuer import TokenPair
from application.karaoke.queries.accounts.check_token_is_current_query import (
    CheckTokenIsCurrentQuery,
)
from application.karaoke.results.accounts.sign_up_result import SignUpResult
from application.karaoke.use_cases.accounts.check_token_is_current_use_case import (
    CheckTokenIsCurrentUseCase,
)
from application.karaoke.use_cases.accounts.demote_admin_use_case import DemoteAdminUseCase
from application.karaoke.use_cases.accounts.guest_sign_in_use_case import GuestSignInUseCase
from application.karaoke.use_cases.accounts.make_admin_use_case import MakeAdminUseCase
from application.karaoke.use_cases.accounts.sign_in_use_case import SignInUseCase
from application.karaoke.use_cases.accounts.sign_up_use_case import SignUpUseCase
from pykaraoke.composition.adapter_factories import (
    ban_repository,
    participant_repository,
    password_hasher,
    token_issuer,
)


def sign_up(command: SignUpCommand) -> SignUpResult:
    return SignUpUseCase(participant_repository(), password_hasher(), token_issuer()).execute(
        command
    )


def sign_in(command: SignInCommand) -> TokenPair:
    return SignInUseCase(
        participant_repository(), password_hasher(), token_issuer(), ban_repository()
    ).execute(command)


def guest_sign_in(command: GuestSignInCommand) -> TokenPair:
    return GuestSignInUseCase(participant_repository(), token_issuer(), ban_repository()).execute(
        command
    )


@transaction.atomic
def make_admin(command: MakeAdminCommand) -> None:
    """Two writes, the admin role and the verification date: both happen or neither."""
    MakeAdminUseCase(participant_repository(), token_issuer()).execute(command)


@transaction.atomic
def demote_admin(command: DemoteAdminCommand) -> None:
    """The role change and the token revocation happen together, or neither."""
    DemoteAdminUseCase(participant_repository(), token_issuer()).execute(command)


def token_is_current(query: CheckTokenIsCurrentQuery) -> bool:
    """False once the role or the token version has changed since the token was issued."""
    return CheckTokenIsCurrentUseCase(participant_repository()).execute(query)
