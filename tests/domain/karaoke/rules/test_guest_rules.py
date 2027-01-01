import pytest

from domain.karaoke.entities.participant_entity import PSEUDO_MAX_LENGTH
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.exceptions.guest_exceptions import InvalidGuestRow
from domain.karaoke.rules.guest_rules import (
    check_guest_fullname,
    check_guest_pseudo,
    parse_guest_invites,
    placement_for_status,
)


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("Confirmé", (Intent.GOING, Placement.ACCEPTED)),
        ("En attente", (Intent.GOING, Placement.WAITING)),
        ("Annulé", (Intent.NOT_GOING, Placement.REFUSED)),
        ("  Confirmé ", (Intent.GOING, Placement.ACCEPTED)),
    ],
)
def test_status_label_maps_to_intent_and_placement(label, expected):
    assert placement_for_status(label) == expected


def test_unknown_status_label_is_a_row_error():
    with pytest.raises(InvalidGuestRow) as refused:
        placement_for_status("Peut-être")

    assert refused.value.code == "unknown_status"


@pytest.mark.parametrize(("raw", "expected"), [("", 0), ("  ", 0), ("0", 0), ("3", 3)])
def test_blank_or_small_guest_count_is_accepted(raw, expected):
    assert parse_guest_invites(raw) == expected


@pytest.mark.parametrize("raw", ["4", "-1", "two", "1.5"])
def test_guest_count_outside_zero_to_three_is_a_row_error(raw):
    with pytest.raises(InvalidGuestRow) as refused:
        parse_guest_invites(raw)

    assert refused.value.code == "invalid_invites"


def test_pseudo_is_trimmed_and_must_fit_the_column():
    assert check_guest_pseudo("  sakura ") == "sakura"
    with pytest.raises(InvalidGuestRow) as blank:
        check_guest_pseudo("   ")
    with pytest.raises(InvalidGuestRow) as too_long:
        check_guest_pseudo("x" * (PSEUDO_MAX_LENGTH + 1))

    assert blank.value.code == too_long.value.code == "invalid_pseudo"


def test_blank_fullname_is_a_row_error():
    with pytest.raises(InvalidGuestRow) as refused:
        check_guest_fullname("  ")

    assert refused.value.code == "invalid_fullname"


def test_response_id_is_trimmed_and_must_fit_the_column():
    from domain.karaoke.entities.participation_entity import RESPONSE_ID_MAX_LENGTH
    from domain.karaoke.rules.guest_rules import check_response_id

    assert check_response_id(" R1 ") == "R1"
    for raw in ("", "   ", "x" * (RESPONSE_ID_MAX_LENGTH + 1)):
        with pytest.raises(InvalidGuestRow) as refused:
            check_response_id(raw)
        assert refused.value.code == "invalid_response_id"


def test_response_id_from_the_sheet_export_is_accepted():
    from domain.karaoke.rules.guest_rules import check_response_id

    sheet_id = "2_" + "a" * 71  # the length of a real Google Forms response id

    assert check_response_id(sheet_id) == sheet_id
