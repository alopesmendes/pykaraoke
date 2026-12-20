from dataclasses import dataclass

from application.karaoke.results.users.user_row_result import UserRow


@dataclass(frozen=True)
class UsersPage:
    count: int
    page: int
    page_size: int
    items: list[UserRow]
