from enum import StrEnum

from domain.karaoke.entities.participation_entity import Intent, Participation, Placement


class SignupStatus(StrEnum):
    """Where a sign-up stands. Every sign-up is in exactly one of these."""

    GOING = "going"
    WAITING = "waiting"
    NOT_GOING = "not_going"
    REFUSED = "refused"


def signup_status(participation: Participation) -> SignupStatus:
    """Said no is `NOT_GOING`, whatever the placement. Otherwise the placement decides."""
    if participation.intent is Intent.NOT_GOING:
        return SignupStatus.NOT_GOING
    if participation.placement is Placement.ACCEPTED:
        return SignupStatus.GOING
    if participation.placement is Placement.WAITING:
        return SignupStatus.WAITING
    return SignupStatus.REFUSED
