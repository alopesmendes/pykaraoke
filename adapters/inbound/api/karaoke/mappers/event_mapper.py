from adapters.inbound.api.karaoke.responses.event_responses import AdminEventResponse, EventResponse


def to_event_response(event) -> EventResponse:
    return EventResponse(
        id=event.id,
        title=event.title,
        place=event.place,
        starts_at=event.starts_at,
        capacity=event.capacity,
        signup_deadline=event.signup_deadline,
        duration_minutes=event.duration_minutes,
    )


def to_admin_event_response(row) -> AdminEventResponse:
    event = row.event
    return AdminEventResponse(
        id=event.id,
        title=event.title,
        place=event.place,
        starts_at=event.starts_at,
        capacity=event.capacity,
        signup_deadline=event.signup_deadline,
        duration_minutes=event.duration_minutes,
        is_closed=row.is_closed,
        seats_taken=row.seats_taken,
    )
