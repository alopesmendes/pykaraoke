import uuid
from collections.abc import Iterable
from datetime import datetime

import pytest

from application.karaoke.interfaces import (
    BanRepository,
    DuetRequestRepository,
    EventRepository,
    ParticipantRepository,
    ParticipationRepository,
    PasswordHasher,
    SongMetadata,
    SongMetadataGateway,
    SongRepository,
    TokenIssuer,
    TokenPair,
)
from domain.karaoke.entities import (
    Ban,
    DuetRequest,
    Event,
    Participant,
    Participation,
    Song,
    SongProvider,
)
from domain.karaoke.exceptions import AlreadyBanned, PseudoTaken, SongAlreadyAdded, SongLookupFailed


class FakeParticipantRepository(ParticipantRepository):
    def __init__(self):
        self.participants: dict[str, Participant] = {}
        self.hashes: dict[str, str] = {}

    def add_with_password(self, participant: Participant, password_hash: str) -> None:
        key = participant.pseudo.lower()
        if key in self.participants:
            raise PseudoTaken(participant.pseudo)
        self.participants[key] = participant
        self.hashes[key] = password_hash

    def find_by_pseudo(self, pseudo: str) -> tuple[Participant, str] | None:
        key = pseudo.lower()
        if key not in self.participants:
            return None
        return self.participants[key], self.hashes[key]

    def get_many(self, participant_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Participant]:
        wanted = set(participant_ids)
        return {p.id: p for p in self.participants.values() if p.id in wanted}


class FakePasswordHasher(PasswordHasher):
    def __init__(self):
        self.calls: list[str] = []

    def hash(self, password: str) -> str:
        self.calls.append("hash")
        return f"hashed:{password}"

    def verify(self, password: str, password_hash: str) -> bool:
        self.calls.append("verify")
        return password_hash == f"hashed:{password}"


class FakeTokenIssuer(TokenIssuer):
    def __init__(self):
        self.revoked: list[uuid.UUID] = []

    @classmethod
    def issue(cls, participant_id: uuid.UUID) -> TokenPair:
        return TokenPair(
            access_token=f"access_token:{participant_id}",
            refresh_token=f"refresh_token:{participant_id}",
        )

    def revoke_all(self, participant_id: uuid.UUID) -> None:
        self.revoked.append(participant_id)


@pytest.fixture
def participants():
    return FakeParticipantRepository()


@pytest.fixture
def hasher():
    return FakePasswordHasher()


@pytest.fixture
def issuer():
    return FakeTokenIssuer()


class FakeEventRepository(EventRepository):
    def __init__(self):
        self.events: dict[uuid.UUID, Event] = {}
        self.locked: list[uuid.UUID] = []

    def lock(self, event_id: uuid.UUID) -> None:
        self.locked.append(event_id)

    def delete(self, event_id: uuid.UUID) -> None:
        self.events.pop(event_id, None)

    def add(self, event: Event) -> None:
        self.events[event.id] = event

    def get(self, event_id: uuid.UUID) -> Event | None:
        return self.events.get(event_id)

    def list_all(self) -> list[Event]:
        return sorted(self.events.values(), key=lambda e: e.starts_at)

    def get_many(self, event_ids: Iterable[uuid.UUID]) -> dict[uuid.UUID, Event]:
        wanted = set(event_ids)
        return {e.id: e for e in self.events.values() if e.id in wanted}


class FakeParticipationRepository(ParticipationRepository):
    def __init__(self, events: FakeEventRepository):
        self.events = events
        self.rows: dict[tuple[uuid.UUID, uuid.UUID], Participation] = {}

    def add(self, participation: Participation) -> None:
        self.rows[(participation.event_id, participation.participant_id)] = participation

    def update(self, participation: Participation) -> None:
        self.rows[(participation.event_id, participation.participant_id)] = participation

    def delete_for_event(self, event_id: uuid.UUID) -> None:
        self.rows = {k: v for k, v in self.rows.items() if k[0] != event_id}

    def get(self, event_id: uuid.UUID, participant_id: uuid.UUID) -> Participation | None:
        return self.rows.get((event_id, participant_id))

    def list_all(self) -> list[Participation]:
        return list(self.rows.values())

    def list_for_event(self, event_id: uuid.UUID) -> list[Participation]:
        rows = [p for p in self.rows.values() if p.event_id == event_id]
        return sorted(rows, key=lambda p: p.signed_up_at)

    def list_for_participant(self, participant_id: uuid.UUID) -> list[Participation]:
        rows = [p for p in self.rows.values() if p.participant_id == participant_id]
        return sorted(rows, key=lambda p: p.signed_up_at)

    def last_before(self, participant_id: uuid.UUID, starts_at: datetime) -> Participation | None:
        earlier = [
            (self.events.events[p.event_id].starts_at, p)
            for p in self.list_for_participant(participant_id)
            if self.events.events[p.event_id].starts_at < starts_at
        ]
        if not earlier:
            return None
        return max(earlier, key=lambda pair: pair[0])[1]


@pytest.fixture
def events():
    return FakeEventRepository()


@pytest.fixture
def participations(events):
    return FakeParticipationRepository(events)


class FakeBanRepository(BanRepository):
    def __init__(self):
        self.bans: list[Ban] = []

    def add(self, ban: Ban) -> None:
        if any(
            b.participant_id == ban.participant_id and b.event_id == ban.event_id for b in self.bans
        ):
            raise AlreadyBanned(str(ban.participant_id))
        self.bans.append(ban)

    def remove(self, participant_id: uuid.UUID, event_id: uuid.UUID | None) -> bool:
        before = len(self.bans)
        self.bans = [
            b
            for b in self.bans
            if not (b.participant_id == participant_id and b.event_id == event_id)
        ]
        return len(self.bans) < before

    def is_globally_banned(self, participant_id: uuid.UUID) -> bool:
        return any(b.participant_id == participant_id and b.event_id is None for b in self.bans)

    def is_banned_from(self, participant_id: uuid.UUID, event_id: uuid.UUID) -> bool:
        return any(
            b.participant_id == participant_id and b.event_id in (None, event_id) for b in self.bans
        )

    def delete_for_event(self, event_id: uuid.UUID) -> None:
        self.bans = [b for b in self.bans if b.event_id != event_id]


@pytest.fixture
def bans():
    return FakeBanRepository()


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


class FakeDuetRequestRepository(DuetRequestRepository):
    def __init__(self):
        self.requests: dict[uuid.UUID, DuetRequest] = {}

    def add(self, request: DuetRequest) -> None:
        self.requests[request.id] = request

    def get(self, request_id):
        return self.requests.get(request_id)

    def update(self, request: DuetRequest) -> None:
        self.requests[request.id] = request

    def list_for_songs(self, song_ids):
        wanted = set(song_ids)
        return [r for r in self.requests.values() if r.song_id in wanted]

    def delete_for_songs(self, song_ids):
        wanted = set(song_ids)
        self.requests = {k: v for k, v in self.requests.items() if v.song_id not in wanted}

    def delete_by_requester(self, requester_id, song_ids):
        wanted = set(song_ids)
        self.requests = {
            k: v
            for k, v in self.requests.items()
            if not (v.requester_id == requester_id and v.song_id in wanted)
        }


class FakeSongMetadata(SongMetadataGateway):
    """Knows the tracks it was given. Anything else fails, as an unconfigured service does."""

    def __init__(self):
        self.tracks: dict[tuple[SongProvider, str], SongMetadata] = {}
        self.calls: list[tuple[SongProvider, str]] = []

    def fetch(self, provider, external_id):
        self.calls.append((provider, external_id))
        if (provider, external_id) not in self.tracks:
            raise SongLookupFailed(external_id)
        return self.tracks[(provider, external_id)]


@pytest.fixture
def songs():
    return FakeSongRepository()


@pytest.fixture
def duets():
    return FakeDuetRequestRepository()


@pytest.fixture
def metadata():
    return FakeSongMetadata()
