from adapters.inbound.api.karaoke.responses.guest_responses import (
    GuestImportReportResponse,
    GuestImportRowErrorResponse,
)
from application.karaoke.results.guests.guest_import_report_result import GuestImportReport


def to_guest_import_response(report: GuestImportReport) -> GuestImportReportResponse:
    return GuestImportReportResponse(
        created=report.created,
        updated=report.updated,
        skipped=report.skipped,
        errors=[
            GuestImportRowErrorResponse(line=error.line, code=error.code) for error in report.errors
        ],
    )
