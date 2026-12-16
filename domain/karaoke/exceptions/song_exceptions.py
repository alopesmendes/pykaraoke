import uuid

from domain.karaoke.exceptions.base_exceptions import KaraokeError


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
