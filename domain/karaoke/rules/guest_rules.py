"""Business rules for the rows of a guest import. Plain Python, no framework imports."""

import re

from domain.karaoke.entities.participant_entity import FULLNAME_MAX_LENGTH, PSEUDO_MAX_LENGTH
from domain.karaoke.entities.participation_entity import RESPONSE_ID_MAX_LENGTH, Intent, Placement
from domain.karaoke.exceptions.guest_exceptions import InvalidGuestRow
from domain.karaoke.rules.event_rules import MAX_INVITES

# The status labels of the sign-up form, as the sheet writes them.
STATUS_PLACEMENTS: dict[str, tuple[Intent, Placement]] = {
    "Confirmé": (Intent.GOING, Placement.ACCEPTED),
    "En attente": (Intent.GOING, Placement.WAITING),
    "Annulé": (Intent.NOT_GOING, Placement.REFUSED),
}

_DIGITS = re.compile(r"[0-9]+")


def check_guest_pseudo(pseudo: str) -> str:
    """A guest's pseudo is not blank and fits the column. Returns it trimmed."""
    cleaned = pseudo.strip()
    if not cleaned or len(cleaned) > PSEUDO_MAX_LENGTH:
        raise InvalidGuestRow("invalid_pseudo")
    return cleaned


def check_guest_fullname(fullname: str) -> str:
    """A guest's full name is not blank and fits the column. Returns it trimmed."""
    cleaned = fullname.strip()
    if not cleaned or len(cleaned) > FULLNAME_MAX_LENGTH:
        raise InvalidGuestRow("invalid_fullname")
    return cleaned


def check_response_id(response_id: str) -> str:
    """The form response id names the participation: not blank, and it fits the column.

    Returns it trimmed.
    """
    cleaned = response_id.strip()
    if not cleaned or len(cleaned) > RESPONSE_ID_MAX_LENGTH:
        raise InvalidGuestRow("invalid_response_id")
    return cleaned


def parse_guest_invites(raw: str) -> int:
    """The guest count from the form. A blank answer means no guest."""
    text = raw.strip()
    if not text:
        return 0
    if not _DIGITS.fullmatch(text) or int(text) > MAX_INVITES:
        raise InvalidGuestRow("invalid_invites")
    return int(text)


def placement_for_status(label: str) -> tuple[Intent, Placement]:
    """The participation intent and placement for a status label of the form."""
    try:
        return STATUS_PLACEMENTS[label.strip()]
    except KeyError:
        raise InvalidGuestRow("unknown_status") from None
