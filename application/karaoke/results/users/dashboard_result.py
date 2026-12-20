from dataclasses import dataclass

from domain.karaoke.rules.dashboard_rules import SignupStatus


@dataclass(frozen=True)
class Dashboard:
    users: int
    globally_banned_users: int
    open_events: int
    closed_events: int
    signups: dict[SignupStatus, int]
    event_bans: int
