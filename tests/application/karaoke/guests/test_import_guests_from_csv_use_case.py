from datetime import date

from application.karaoke.commands.guests.guest_import_row import GuestImportRow
from application.karaoke.commands.guests.import_guests_command import ImportGuestsCommand
from application.karaoke.use_cases.guests.import_guests_from_csv_use_case import (
    ImportGuestsFromCsvUseCase,
)
from domain.karaoke.entities.participant_entity import ParticipantRole
from domain.karaoke.entities.participation_entity import Intent, Placement
from domain.karaoke.rules.event_rules import starts_at_on
from tests.fakes.builders.event_builders import add_big_event
from tests.fakes.builders.playlist_builders import BEFORE_DEADLINE, START, add_person, seat

SATURDAY = date(2027, 1, 10)
NEXT_SATURDAY = date(2027, 1, 17)


def row(line=2, pseudo="sakura", status="Confirmé", invites="0", response_id=None, fullname=None):
    return GuestImportRow(
        line=line,
        pseudo=pseudo,
        fullname=fullname or pseudo.title(),
        status=status,
        invites=invites,
        response_id=f"resp-{pseudo}-{line}" if response_id is None else response_id,
    )


def run(events, participants, participations, day, *rows, replace=False):
    return ImportGuestsFromCsvUseCase(events, participants, participations).execute(
        ImportGuestsCommand(event_date=day, rows=tuple(rows), now=BEFORE_DEADLINE, replace=replace)
    )


def test_import_creates_event_when_missing(events, participants, participations):
    run(events, participants, participations, NEXT_SATURDAY, row())

    [event] = events.list_all()
    assert event.starts_at == starts_at_on(NEXT_SATURDAY)


def test_import_reuses_existing_event(events, participants, participations):
    event = add_big_event(events, starts_at=START)

    run(events, participants, participations, SATURDAY, row())

    assert list(events.events) == [event.id]


def test_import_creates_guest_and_participation_for_the_event(events, participants, participations):
    event = add_big_event(events, starts_at=START)

    report = run(events, participants, participations, SATURDAY, row(invites="2"))

    assert report.created == 1
    [guest] = participants.list_guests()
    assert (guest.pseudo, guest.role) == ("sakura", ParticipantRole.GUEST)
    [participation] = participations.list_for_event(event.id)
    assert participation.participant_id == guest.id
    assert participation.invites == 2


def test_import_matches_guest_by_pseudo(events, participants, participations):
    run(events, participants, participations, SATURDAY, row(pseudo="Sakura", line=2))

    run(events, participants, participations, NEXT_SATURDAY, row(pseudo="sakura", line=2))

    assert len(participants.list_guests()) == 1
    guest = participants.list_guests()[0]
    assert len(participations.list_for_participant(guest.id)) == 2


def test_import_updates_participation_by_response_id(events, participants, participations):
    event = add_big_event(events, starts_at=START)
    run(events, participants, participations, SATURDAY, row(response_id="R1", status="Confirmé"))

    report = run(
        events,
        participants,
        participations,
        SATURDAY,
        row(response_id="R1", status="En attente", invites="2"),
    )

    assert report.updated == 1
    [participation] = participations.list_for_event(event.id)
    assert (participation.placement, participation.invites) == (Placement.WAITING, 2)
    assert participation.response_id == "R1"


def test_import_creates_guest_when_pseudo_matches_a_user(events, participants, participations):
    user_id = add_person(participants, "marie")

    run(events, participants, participations, SATURDAY, row(pseudo="marie"))

    assert participants.participants["marie"].id == user_id
    assert participants.participants["marie"].role is ParticipantRole.PARTICIPANT
    [guest] = participants.list_guests()
    assert guest.id != user_id


def test_import_maps_french_status_to_participation_status(events, participants, participations):
    event = add_big_event(events, starts_at=START)

    run(
        events,
        participants,
        participations,
        SATURDAY,
        row(pseudo="a", line=2, status="Confirmé"),
        row(pseudo="b", line=3, status="En attente"),
        row(pseudo="c", line=4, status="Annulé"),
    )

    by_pseudo = {participants.find_guest_by_pseudo(name).id: name for name in ("a", "b", "c")}
    seen = {
        by_pseudo[p.participant_id]: (p.intent, p.placement)
        for p in participations.list_for_event(event.id)
    }
    assert seen == {
        "a": (Intent.GOING, Placement.ACCEPTED),
        "b": (Intent.GOING, Placement.WAITING),
        "c": (Intent.NOT_GOING, Placement.REFUSED),
    }


def test_import_stores_guest_count_without_creating_accounts(events, participants, participations):
    event = add_big_event(events, starts_at=START)

    run(events, participants, participations, SATURDAY, row(pseudo="nana", invites="3"))

    [guest] = participants.list_guests()
    [participation] = participations.list_for_event(event.id)
    assert participation.invites == 3
    assert guest.id not in {p.id for p in participants.participants.values()}


def test_import_creates_no_duplicates_when_file_is_imported_twice(
    events, participants, participations
):
    event = add_big_event(events, starts_at=START)
    rows = (row(pseudo="a", line=2), row(pseudo="b", line=3))
    run(events, participants, participations, SATURDAY, *rows)

    report = run(events, participants, participations, SATURDAY, *rows)

    assert (report.created, report.updated, report.skipped) == (0, 0, 2)
    assert len(participants.list_guests()) == 2
    assert len(participations.list_for_event(event.id)) == 2


def test_import_reports_created_updated_skipped_and_row_errors(
    events, participants, participations
):
    run(events, participants, participations, SATURDAY, row(pseudo="a", response_id="R1"))
    run(events, participants, participations, SATURDAY, row(pseudo="b", response_id="R2"))

    report = run(
        events,
        participants,
        participations,
        SATURDAY,
        row(pseudo="a", response_id="R1"),  # skipped: unchanged
        row(pseudo="b", response_id="R2", status="En attente"),  # updated
        row(pseudo="c", response_id="R3", status="Peut-être", line=4),  # unknown status
        row(pseudo="d", response_id="", line=5),  # no response id
    )

    assert (report.created, report.updated, report.skipped) == (0, 1, 1)
    assert [(e.line, e.code) for e in report.errors] == [
        (4, "unknown_status"),
        (5, "invalid_response_id"),
    ]


def test_import_refuses_a_second_row_of_the_same_guest_in_one_event(
    events, participants, participations
):
    event = add_big_event(events, starts_at=START)

    report = run(
        events,
        participants,
        participations,
        SATURDAY,
        row(pseudo="a", response_id="R1", line=2),
        row(pseudo="a", response_id="R2", line=3),
    )

    assert report.created == 1
    assert [(e.line, e.code) for e in report.errors] == [(3, "already_signed_up")]
    assert len(participations.list_for_event(event.id)) == 1


def test_a_confirmed_guest_waits_when_the_event_has_no_seat_left(
    events, participants, participations
):
    event = add_big_event(events, starts_at=START, capacity=2)

    run(
        events,
        participants,
        participations,
        SATURDAY,
        row(pseudo="a", line=2, status="Confirmé"),
        row(pseudo="b", line=3, status="Confirmé"),
        row(pseudo="c", line=4, status="Confirmé"),
    )

    placements = [
        participations.get(event.id, participants.find_guest_by_pseudo(name).id).placement
        for name in ("a", "b", "c")
    ]
    assert sorted(p.value for p in placements) == ["accepted", "accepted", "waiting"]


def test_a_confirmed_group_waits_when_its_guests_do_not_fit(events, participants, participations):
    event = add_big_event(events, starts_at=START, capacity=2)

    run(
        events,
        participants,
        participations,
        SATURDAY,
        row(pseudo="a", status="Confirmé", invites="2"),
    )

    guest = participants.find_guest_by_pseudo("a")
    assert participations.get(event.id, guest.id).placement is Placement.WAITING


def test_reimporting_keeps_the_seat_a_confirmed_guest_already_holds(
    events, participants, participations
):
    event = add_big_event(events, starts_at=START, capacity=1)
    run(events, participants, participations, SATURDAY, row(pseudo="a", status="Confirmé"))

    run(events, participants, participations, SATURDAY, row(pseudo="a", status="Confirmé"))

    guest = participants.find_guest_by_pseudo("a")
    assert participations.get(event.id, guest.id).placement is Placement.ACCEPTED


def test_replace_removes_guest_participations_not_in_the_rows(events, participants, participations):
    event = add_big_event(events, starts_at=START)
    run(
        events,
        participants,
        participations,
        SATURDAY,
        row(pseudo="sakura", response_id="R1"),
        row(pseudo="nana", response_id="R2"),
    )

    run(
        events,
        participants,
        participations,
        SATURDAY,
        row(pseudo="sakura", response_id="R1"),
        replace=True,
    )

    assert [p.response_id for p in participations.list_for_event(event.id)] == ["R1"]


def test_replace_keeps_participants_who_are_not_guests(events, participants, participations):
    event = add_big_event(events, starts_at=START)
    ayu = add_person(participants, "ayu")
    seat(participations, event, ayu)
    run(events, participants, participations, SATURDAY, row(pseudo="sakura", response_id="R1"))

    run(events, participants, participations, SATURDAY, replace=True)

    assert participations.get(event.id, ayu) is not None


def test_replace_deletes_guest_left_with_no_evening(events, participants, participations):
    add_big_event(events, starts_at=START)
    run(events, participants, participations, SATURDAY, row(pseudo="sakura", response_id="R1"))

    run(events, participants, participations, SATURDAY, replace=True)

    assert participants.list_guests() == []


def test_replace_keeps_the_event_and_its_capacity(events, participants, participations):
    event = add_big_event(events, capacity=5, starts_at=START)
    run(events, participants, participations, SATURDAY, row(pseudo="sakura", response_id="R1"))

    run(events, participants, participations, SATURDAY, replace=True)

    [kept] = events.list_all()
    assert (kept.id, kept.capacity) == (event.id, 5)


def test_replace_with_empty_rows_removes_every_sheet_guest_of_the_event(
    events, participants, participations
):
    event = add_big_event(events, starts_at=START)
    run(
        events,
        participants,
        participations,
        SATURDAY,
        row(pseudo="sakura", response_id="R1"),
        row(pseudo="nana", response_id="R2"),
    )

    run(events, participants, participations, SATURDAY, replace=True)

    assert participations.list_for_event(event.id) == []


def test_import_without_replace_ignores_missing_rows(events, participants, participations):
    event = add_big_event(events, starts_at=START)
    run(
        events,
        participants,
        participations,
        SATURDAY,
        row(pseudo="sakura", response_id="R1"),
        row(pseudo="nana", response_id="R2"),
    )

    run(events, participants, participations, SATURDAY, row(pseudo="sakura", response_id="R1"))

    assert len(participations.list_for_event(event.id)) == 2


def test_replace_sent_twice_changes_nothing_more(events, participants, participations):
    event = add_big_event(events, starts_at=START)
    rows = (row(pseudo="sakura", response_id="R1"),)
    run(events, participants, participations, SATURDAY, *rows, replace=True)
    before = participations.list_for_event(event.id)

    report = run(events, participants, participations, SATURDAY, *rows, replace=True)

    assert (report.created, report.updated, report.errors) == (0, 0, ())
    assert participations.list_for_event(event.id) == before
