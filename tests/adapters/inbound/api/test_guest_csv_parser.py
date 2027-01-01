"""The sheet's CSV export: a title and a summary, then one table per section, each with a header."""

import pytest

from adapters.inbound.api.karaoke.parsers.guest_csv_parser import InvalidGuestCsv, parse_guest_csv

SHEET_HEADER = (
    "N°,Nom & Prénom,Pseudo,Invités,Total Pers.,Remarques,Date Inscription,Statut,"
    "ID Réponse (ne pas modifier)"
)
SHEET_EXPORT = "\n".join(
    [
        "🎤 samedi 16 / 01 / 2027    •    📍 https://example.test/place,,,,",
        ",,,,,,,,",
        "CAPACITÉ MAX,CONFIRMÉS,INVITÉS,PLACES RESTANTES,STATUT SOIRÉE,,,,",
        "18,2,1,16,DISPONIBLE ✅,,,,",
        ",,,,,,,,",
        "✅ CONFIRMÉS  (2 personnes),,,,,,,,",
        SHEET_HEADER,
        "1,Jane Doe,Ayu,1,2,,01/01/2027 16:59,Confirmé," + "2_" + "a" * 71,
        "2,John Roe,Nana,0,1,,01/01/2027 17:02,Confirmé,R-2",
        ",,,,,,,,",
        "⏳ LISTE D'ATTENTE  (0 personne),,,,,,,,",
        SHEET_HEADER,
        "— Aucune personne pour le moment —,,,,,,,,",
        ",,,,,,,,",
        "❌ ANNULÉS  (1 personne),,,,,,,,",
        SHEET_HEADER,
        "3,Ken Oh,Kenny,0,0,,01/01/2027 18:00,Annulé,R-3",
    ]
)


def test_reads_every_section_and_skips_the_title_summary_and_placeholders():
    rows = parse_guest_csv(SHEET_EXPORT.encode("utf-8"))

    assert [(row.pseudo, row.status, row.invites) for row in rows] == [
        ("Ayu", "Confirmé", "1"),
        ("Nana", "Confirmé", "0"),
        ("Kenny", "Annulé", "0"),
    ]


def test_keeps_a_response_id_longer_than_sixty_four_characters():
    rows = parse_guest_csv(SHEET_EXPORT.encode("utf-8"))

    assert len(rows[0].response_id) == 73


def test_refuses_a_file_with_no_table_and_names_what_is_missing():
    with pytest.raises(InvalidGuestCsv, match="missing columns"):
        parse_guest_csv(b"Just,some,text\n1,2,3\n")
