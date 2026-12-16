from adapters.inbound.api.karaoke.responses.song_responses import (
    BudgetResponse,
    PlaylistPageResponse,
    SongResponse,
    SongSummaryResponse,
)


def to_song_summary_response(song) -> SongSummaryResponse:
    return SongSummaryResponse(
        id=song.id,
        url=song.url,
        provider=song.provider.value,
        title=song.title,
        duration_seconds=song.duration_seconds,
        added_at=song.added_at,
    )


def to_song_response(item) -> SongResponse:
    song = item.song
    return SongResponse(
        id=song.id,
        url=song.url,
        provider=song.provider.value,
        title=song.title,
        duration_seconds=song.duration_seconds,
        owner_pseudo=item.owner_pseudo,
        is_mine=item.is_mine,
        added_at=song.added_at,
        co_singers=item.co_singers,
    )


def to_playlist_page_response(page) -> PlaylistPageResponse:
    return PlaylistPageResponse(
        count=page.count,
        page=page.page,
        page_size=page.page_size,
        results=[to_song_response(item) for item in page.items],
    )


def to_budget_response(budget) -> BudgetResponse:
    return BudgetResponse(
        event_seconds=budget.event_seconds,
        singers=budget.singers,
        share_seconds=budget.share_seconds,
        approx_songs=budget.approx_songs,
        used_seconds=budget.used_seconds,
        remaining_share_seconds=budget.remaining_share_seconds,
        event_remaining_seconds=budget.event_remaining_seconds,
    )
