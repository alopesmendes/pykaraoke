from adapters.inbound.api.karaoke.responses.user_responses import (
    UserDetailResponse,
    UserEventResponse,
    UserRowResponse,
    UsersPageResponse,
)
from application.karaoke.results.users.user_detail_result import UserDetail
from application.karaoke.results.users.user_event_entry_result import UserEventEntry
from application.karaoke.results.users.user_row_result import UserRow
from application.karaoke.results.users.users_page_result import UsersPage


def to_user_row_response(row: UserRow) -> UserRowResponse:
    return UserRowResponse(
        id=row.id,
        pseudo=row.pseudo,
        fullname=row.fullname,
        created_at=row.created_at,
        karaoke_count=row.karaoke_count,
        is_globally_banned=row.is_globally_banned,
        is_verified=row.is_verified,
        role=row.role.value,
        event_status=None if row.event_status is None else row.event_status.value,
    )


def to_users_page_response(page: UsersPage) -> UsersPageResponse:
    return UsersPageResponse(
        count=page.count,
        page=page.page,
        page_size=page.page_size,
        results=[to_user_row_response(row) for row in page.items],
    )


def to_user_event_response(entry: UserEventEntry) -> UserEventResponse:
    return UserEventResponse(
        event_id=entry.event_id,
        title=entry.title,
        place=entry.place,
        starts_at=entry.starts_at,
        intent=None if entry.intent is None else entry.intent.value,
        placement=None if entry.placement is None else entry.placement.value,
        invites=entry.invites,
        is_banned=entry.is_banned,
    )


def to_user_detail_response(detail: UserDetail) -> UserDetailResponse:
    return UserDetailResponse(
        id=detail.id,
        pseudo=detail.pseudo,
        fullname=detail.fullname,
        created_at=detail.created_at,
        is_staff=detail.is_staff,
        is_globally_banned=detail.is_globally_banned,
        is_verified=detail.is_verified,
        events=[to_user_event_response(entry) for entry in detail.events],
    )
