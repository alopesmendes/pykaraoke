"""Wiring of the admin user list, user detail and user deletion."""

from django.db import transaction

from application.karaoke.commands.users.delete_user_command import DeleteUserCommand
from application.karaoke.queries.users.get_user_detail_query import GetUserDetailQuery
from application.karaoke.queries.users.list_users_query import ListUsersQuery
from application.karaoke.results.users.user_detail_result import UserDetail
from application.karaoke.results.users.users_page_result import UsersPage
from application.karaoke.use_cases.users.delete_user_use_case import DeleteUserUseCase
from application.karaoke.use_cases.users.get_user_detail_use_case import GetUserDetailUseCase
from application.karaoke.use_cases.users.list_users_use_case import ListUsersUseCase
from pykaraoke.composition.adapter_factories import (
    ban_repository,
    event_repository,
    participant_repository,
    participation_repository,
    token_issuer,
)


def list_users(query: ListUsersQuery) -> UsersPage:
    return ListUsersUseCase(
        event_repository(), participant_repository(), participation_repository(), ban_repository()
    ).execute(query)


def get_user_detail(query: GetUserDetailQuery) -> UserDetail:
    return GetUserDetailUseCase(
        event_repository(), participant_repository(), participation_repository(), ban_repository()
    ).execute(query)


@transaction.atomic
def delete_user(command: DeleteUserCommand) -> None:
    DeleteUserUseCase(participant_repository(), token_issuer()).execute(command)
