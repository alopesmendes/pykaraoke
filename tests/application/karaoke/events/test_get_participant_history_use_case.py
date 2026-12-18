from datetime import timedelta

from application.karaoke.queries.events.get_participant_history_query import (
    GetParticipantHistoryQuery,
)
from application.karaoke.use_cases.events.get_participant_history_use_case import (
    GetParticipantHistoryUseCase,
)
from tests.fakes.builders.event_builders import add_big_event, join_event
from tests.fakes.builders.playlist_builders import BEFORE_DEADLINE, START


def test_history_lists_each_event_the_participant_signed_up_to(events, participations, bans):
    earlier = add_big_event(events, starts_at=START - timedelta(days=7))
    later = add_big_event(events, starts_at=START)
    who, _ = join_event(
        events, participations, bans, earlier, invites=1, now=BEFORE_DEADLINE - timedelta(days=7)
    )
    join_event(events, participations, bans, later, invites=0, now=BEFORE_DEADLINE, who=who)

    history = GetParticipantHistoryUseCase(events, participations).execute(
        GetParticipantHistoryQuery(participant_id=who)
    )

    assert [(h.event_id, h.invites) for h in history] == [(earlier.id, 1), (later.id, 0)]
