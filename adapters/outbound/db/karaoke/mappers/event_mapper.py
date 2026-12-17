from adapters.outbound.db.karaoke.models.event_model import EventModel
from domain.karaoke.entities.event_entity import Event


def to_event_entity(row: EventModel) -> Event:
    return Event(
        id=row.id,
        title=row.title,
        place=row.place,
        starts_at=row.starts_at,
        capacity=row.capacity,
        signup_deadline=row.signup_deadline,
        duration_minutes=row.duration_minutes,
    )
