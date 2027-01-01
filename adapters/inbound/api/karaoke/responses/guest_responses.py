from dataclasses import dataclass

from adapters.inbound.api.karaoke.responses.common_responses import ResponseBody


@dataclass(frozen=True)
class GuestImportRowErrorResponse(ResponseBody):
    line: int
    code: str


@dataclass(frozen=True)
class GuestImportReportResponse(ResponseBody):
    created: int
    updated: int
    skipped: int
    errors: list[GuestImportRowErrorResponse]
