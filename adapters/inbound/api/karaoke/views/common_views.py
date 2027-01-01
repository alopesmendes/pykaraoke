"""What every karaoke view shares: the no-store header and the refusals."""

from django.utils.translation import gettext_lazy as _
from rest_framework import status
from rest_framework.response import Response

from domain.karaoke.exceptions.ban_exceptions import (
    AlreadyBanned,
    BannedFromEvent,
    BanNotFound,
    GuestCannotBeBanned,
)
from domain.karaoke.exceptions.base_exceptions import KaraokeError
from domain.karaoke.exceptions.duet_request_exceptions import (
    CannotDuetOwnSong,
    DuetAlreadyRequested,
    DuetRequestNotFound,
    InvalidDuetAnswer,
)
from domain.karaoke.exceptions.event_exceptions import (
    CapacityBelowSeatsTaken,
    EventClosed,
    EventNotFound,
    EventStarted,
    InvalidEvent,
)
from domain.karaoke.exceptions.participant_exceptions import (
    CannotDeleteSelf,
    CannotDeleteStaff,
    ParticipantNotFound,
    UserNotFound,
)
from domain.karaoke.exceptions.participation_exceptions import (
    AlreadySignedUp,
    InvalidInvites,
    InviteOverflow,
    ParticipationNotFound,
)
from domain.karaoke.exceptions.song_exceptions import (
    InvalidSongDuration,
    InvalidSongUrl,
    NotASinger,
    NotSongOwner,
    SongNotFound,
    TimeShareReached,
)

NO_STORE = {"Cache-Control": "no-store"}


def refusal(exc: KaraokeError) -> Response:
    """Turn a domain refusal into the status and message the API promises.

    Verification refusals also carry a `code` and sometimes `Retry-After`, so verification_views.py
    keeps its own table. Route a new verification exception there.
    """
    status_code, message = {
        EventNotFound: (status.HTTP_404_NOT_FOUND, _("Not found")),
        ParticipantNotFound: (status.HTTP_401_UNAUTHORIZED, _("Sign in again")),
        UserNotFound: (status.HTTP_404_NOT_FOUND, _("Not found")),
        CannotDeleteSelf: (status.HTTP_409_CONFLICT, _("You cannot delete your own account")),
        CannotDeleteStaff: (status.HTTP_409_CONFLICT, _("An admin account cannot be deleted")),
        EventClosed: (status.HTTP_404_NOT_FOUND, _("Not found")),
        ParticipationNotFound: (status.HTTP_404_NOT_FOUND, _("Not found")),
        AlreadySignedUp: (status.HTTP_409_CONFLICT, _("You already signed up to this event")),
        InviteOverflow: (status.HTTP_409_CONFLICT, _("Not enough places left for these invites")),
        InvalidInvites: (status.HTTP_400_BAD_REQUEST, _("Invites must be between 0 and 3")),
        InvalidEvent: (status.HTTP_400_BAD_REQUEST, _("Invalid event details")),
        EventStarted: (status.HTTP_409_CONFLICT, _("The event has already started")),
        CapacityBelowSeatsTaken: (
            status.HTTP_409_CONFLICT,
            _("Not enough places: more seats are taken than the new capacity"),
        ),
        BannedFromEvent: (status.HTTP_403_FORBIDDEN, _("You cannot sign up to this event")),
        AlreadyBanned: (status.HTTP_409_CONFLICT, _("This participant is already banned")),
        BanNotFound: (status.HTTP_404_NOT_FOUND, _("Not found")),
        GuestCannotBeBanned: (
            status.HTTP_409_CONFLICT,
            _("A guest is cancelled on the sheet, not banned"),
        ),
        InvalidSongUrl: (status.HTTP_400_BAD_REQUEST, _("Use a YouTube link")),
        InvalidSongDuration: (
            status.HTTP_400_BAD_REQUEST,
            _("The length must be between 10 seconds and 20 minutes"),
        ),
        SongNotFound: (status.HTTP_404_NOT_FOUND, _("Not found")),
        NotSongOwner: (
            status.HTTP_403_FORBIDDEN,
            _("Only the singer who added this song can change it"),
        ),
        NotASinger: (
            status.HTTP_403_FORBIDDEN,
            _("Only accepted, going participants can add songs or ask for duets"),
        ),
        TimeShareReached: (status.HTTP_409_CONFLICT, _("Your time share is used up")),
        DuetRequestNotFound: (status.HTTP_404_NOT_FOUND, _("Not found")),
        DuetAlreadyRequested: (
            status.HTTP_409_CONFLICT,
            _("You already asked to sing this song together"),
        ),
        CannotDuetOwnSong: (status.HTTP_409_CONFLICT, _("You already sing this song")),
        InvalidDuetAnswer: (status.HTTP_400_BAD_REQUEST, _("A duet is accepted or declined")),
    }.get(type(exc), (status.HTTP_400_BAD_REQUEST, _("Invalid request")))
    return Response({"detail": message}, status=status_code, headers=NO_STORE)
