from dataclasses import dataclass

from adapters.inbound.api.karaoke.responses.common_responses import ResponseBody


@dataclass(frozen=True)
class SignupCountsResponse(ResponseBody):
    going: int
    waiting: int
    not_going: int
    refused: int


@dataclass(frozen=True)
class DashboardResponse(ResponseBody):
    users: int
    globally_banned_users: int
    open_events: int
    closed_events: int
    signups: SignupCountsResponse
    event_bans: int
