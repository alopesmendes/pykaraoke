"""Wiring of the account use cases."""

from application.karaoke.commands.accounts.make_admin_command import MakeAdminCommand
from application.karaoke.commands.accounts.sign_in_command import SignInCommand
from application.karaoke.commands.accounts.sign_up_command import SignUpCommand
from application.karaoke.ports.security.token_issuer import TokenPair
from application.karaoke.results.accounts.sign_up_result import SignUpResult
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


def make_admin(command: MakeAdminCommand) -> None:
    MakeAdminUseCase(participant_repository()).execute(command)
