import uuid
from datetime import UTC, datetime

import pytest

from domain.karaoke.entities.participation_entity import Intent, Participation, Placement
from domain.karaoke.rules.dashboard_rules import SignupStatus, signup_status


def participation(intent: Intent, placement: Placement) -> Participation:
    return Participation(
        id=uuid.uuid4(),
        event_id=uuid.uuid4(),
        participant_id=uuid.uuid4(),
        intent=intent,
        placement=placement,
        invites=0,
        signed_up_at=datetime(2027, 1, 1, tzinfo=UTC),
    )


@pytest.mark.parametrize(
    ("intent", "placement", "expected"),
    [
        (Intent.GOING, Placement.ACCEPTED, SignupStatus.GOING),
        (Intent.GOING, Placement.WAITING, SignupStatus.WAITING),
        (Intent.GOING, Placement.REFUSED, SignupStatus.REFUSED),
        (Intent.NOT_GOING, Placement.ACCEPTED, SignupStatus.NOT_GOING),
        (Intent.NOT_GOING, Placement.WAITING, SignupStatus.NOT_GOING),
        (Intent.NOT_GOING, Placement.REFUSED, SignupStatus.NOT_GOING),
    ],
)
def test_each_intent_and_placement_falls_in_exactly_one_status(intent, placement, expected):
    assert signup_status(participation(intent, placement)) is expected


def test_every_combination_has_a_status():
    combos = [(i, p) for i in Intent for p in Placement]

    assert {signup_status(participation(i, p)) for i, p in combos} == set(SignupStatus)
