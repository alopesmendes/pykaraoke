from adapters.inbound.api.karaoke.responses.duet_responses import (
    DuetInboxItemResponse,
    DuetResponse,
)


def to_duet_response(duet) -> DuetResponse:
    return DuetResponse(id=duet.id, song_id=duet.song_id, status=duet.status.value)


def to_duet_inbox_item_response(item) -> DuetInboxItemResponse:
    return DuetInboxItemResponse(
        id=item.request.id,
        song_id=item.request.song_id,
        song_title=item.song_title,
        requester_pseudo=item.requester_pseudo,
        status=item.request.status.value,
    )
