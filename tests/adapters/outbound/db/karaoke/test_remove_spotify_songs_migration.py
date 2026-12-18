"""Migration 0006 deletes every Spotify song, and what hangs on it, and keeps the YouTube ones."""

import uuid
from datetime import UTC, datetime

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

BEFORE = [("karaoke", "0005_playlist")]
AFTER = [("karaoke", "0006_remove_spotify_songs")]
NOW = datetime(2027, 1, 1, tzinfo=UTC)

pytestmark = pytest.mark.django_db(transaction=True)


def migrate(targets):
    executor = MigrationExecutor(connection)
    executor.migrate(targets)
    return MigrationExecutor(connection).loader.project_state(targets).apps


def test_spotify_songs_and_their_duet_requests_are_deleted_and_youtube_songs_stay():
    old = migrate(BEFORE)
    event = old.get_model("karaoke", "EventModel").objects.create(
        title="Karaoke",
        place="Chez Marie",
        starts_at=NOW,
        capacity=5,
        signup_deadline=NOW,
    )
    people = old.get_model("karaoke", "ParticipantModel")
    owner = people.objects.create(fullname="Marie Curie", pseudo="marie", created_at=NOW)
    other = people.objects.create(fullname="Ana Curie", pseudo="ana", created_at=NOW)
    songs = old.get_model("karaoke", "SongModel")
    fields = {"event": event, "owner": owner, "title": "T", "duration_seconds": 180}
    spotify = songs.objects.create(
        id=uuid.uuid4(), provider="spotify", external_id="s" * 22, url="u", added_at=NOW, **fields
    )
    kept = songs.objects.create(
        id=uuid.uuid4(), provider="youtube", external_id="y" * 11, url="u", added_at=NOW, **fields
    )
    old.get_model("karaoke", "DuetRequestModel").objects.create(
        song=spotify, requester=other, status="pending", created_at=NOW
    )

    new = migrate(AFTER)

    assert list(new.get_model("karaoke", "SongModel").objects.values_list("id", flat=True)) == [
        kept.id
    ]
    assert new.get_model("karaoke", "DuetRequestModel").objects.count() == 0
    migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
