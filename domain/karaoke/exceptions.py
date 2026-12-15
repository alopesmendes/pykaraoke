import uuid


class KaraokeError(Exception):
    """Base for every domain error, so callers can catch them all at once."""


class InvalidParticipantData(KaraokeError):
    """A participant field breaks a business rule (length)."""


class PseudoTaken(KaraokeError):
    """Another participant already uses this pseudo."""


class InvalidCredentials(KaraokeError):
    """Pseudo or password is wrong. Never says which."""


class InviteOverflow(KaraokeError):
    """The new invite count does not fit in the event's remaining capacity."""


class InvalidInvites(KaraokeError):
    """An invite count is negative."""


class InvalidEvent(KaraokeError):
    """An event breaks a business rule: capacity below 1, or a deadline after the start."""


class EventNotFound(KaraokeError):
    """No event has this id."""


class EventClosed(KaraokeError):
    """The event is over: participants can no longer see or change it."""


class ParticipantNotFound(KaraokeError):
    """The token names a participant who no longer exists."""


class ParticipationNotFound(KaraokeError):
    """The participant has not signed up to this event."""


class AlreadySignedUp(KaraokeError):
    """The participant already signed up to this event."""


class EventStarted(KaraokeError):
    """The event has started, so it can no longer be deleted."""


class BannedFromEvent(KaraokeError):
    """The participant is banned from this event and cannot sign up or change anything there."""


class AlreadyBanned(KaraokeError):
    """This participant already has a ban with the same scope."""


class BanNotFound(KaraokeError):
    """There is no ban to lift for this participant and scope."""


class InvalidSongUrl(KaraokeError):
    """The link is not a YouTube or Spotify track link."""


class InvalidSongDuration(KaraokeError):
    """A manual duration is outside the allowed bounds."""


class DurationRequired(KaraokeError):
    """The song length could not be looked up and the singer gave no length."""


class SongLookupFailed(KaraokeError):
    """The metadata service could not give the song's length."""


class SongAlreadyAdded(KaraokeError):
    """The same song is already in this event's playlist. Carries the existing song's id."""

    def __init__(self, song_id: uuid.UUID):
        super().__init__(str(song_id))
        self.song_id = song_id


class SongNotFound(KaraokeError):
    """No song with this id in this event."""


class NotSongOwner(KaraokeError):
    """Only the participant who added the song may change or remove it."""


class NotASinger(KaraokeError):
    """Only accepted, going participants may add songs or ask for duets."""


class TimeShareReached(KaraokeError):
    """The singer's used time is at or over their share, so no more songs."""


class DuetRequestNotFound(KaraokeError):
    """No duet request with this id for this event."""


class DuetAlreadyRequested(KaraokeError):
    """This singer already asked to sing this song together."""


class CannotDuetOwnSong(KaraokeError):
    """The owner already sings their own song."""


class InvalidDuetAnswer(KaraokeError):
    """A duet can only be accepted or declined."""
