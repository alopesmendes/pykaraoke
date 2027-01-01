from adapters.inbound.api.karaoke.responses.participant_responses import (
    AdminHistoryResponse,
    HistoryResponse,
    ProfileResponse,
)


def to_profile_response(profile) -> ProfileResponse:
    return ProfileResponse(
        pseudo=profile.pseudo,
        fullname=profile.fullname,
        is_staff=profile.is_staff,
        is_verified=profile.is_verified,
        role=profile.role.value,
    )


def to_history_response(entry) -> HistoryResponse:
    return HistoryResponse(
        id=entry.event_id,
        title=entry.title,
        place=entry.place,
        starts_at=entry.starts_at,
        placement=entry.placement.value,
        intent=entry.intent.value,
    )


def to_admin_history_response(entry) -> AdminHistoryResponse:
    return AdminHistoryResponse(
        event_id=entry.event_id,
        title=entry.title,
        place=entry.place,
        starts_at=entry.starts_at,
        placement=entry.placement.value,
        intent=entry.intent.value,
        invites=entry.invites,
    )
