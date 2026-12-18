from dataclasses import dataclass


@dataclass(frozen=True)
class Budget:
    event_seconds: int
    singers: int
    share_seconds: int
    approx_songs: int
    used_seconds: int
    remaining_share_seconds: int
    event_remaining_seconds: int
