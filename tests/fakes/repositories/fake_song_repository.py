import uuid

from application.karaoke.ports.repositories.song_repository import SongRepository
from domain.karaoke.entities.song_entity import Song
from domain.karaoke.exceptions.song_exceptions import SongAlreadyAdded


class FakeSongRepository(SongRepository):
    def __init__(self):
        self.songs: dict[uuid.UUID, Song] = {}

    def add(self, song: Song) -> None:
        for other in self.songs.values():
            if (
                other.event_id == song.event_id
                and other.provider is song.provider
                and other.external_id == song.external_id
            ):
                raise SongAlreadyAdded(other.id)
        self.songs[song.id] = song

    def get(self, song_id: uuid.UUID) -> Song | None:
        return self.songs.get(song_id)

    def update(self, song: Song) -> None:
        self.songs[song.id] = song

    def delete(self, song_id: uuid.UUID) -> None:
        self.songs.pop(song_id, None)

    def find_by_external(self, event_id, provider, external_id):
        for song in self.songs.values():
            if (
                song.event_id == event_id
                and song.provider is provider
                and song.external_id == external_id
            ):
                return song
        return None

    def _in_order(self, songs):
        return sorted(songs, key=lambda s: (s.added_at, str(s.id)))

    def list_for_owner(self, event_id, owner_id):
        return self._in_order(
            s for s in self.songs.values() if s.event_id == event_id and s.owner_id == owner_id
        )

    def list_for_event(self, event_id):
        return self._in_order(s for s in self.songs.values() if s.event_id == event_id)

    def list_for_participant(self, participant_id):
        return self._in_order(s for s in self.songs.values() if s.owner_id == participant_id)

    def list_page(self, event_id, *, limit, offset):
        return self.list_for_event(event_id)[offset : offset + limit]

    def count(self, event_id):
        return len(self.list_for_event(event_id))

    def delete_for_event(self, event_id):
        self.songs = {k: v for k, v in self.songs.items() if v.event_id != event_id}
