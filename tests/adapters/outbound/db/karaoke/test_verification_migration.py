import uuid
from datetime import UTC, datetime

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

BEFORE = [("karaoke", "0006_remove_spotify_songs")]
AFTER = [("karaoke", "0007_verification")]
NOW = datetime(2027, 1, 1, tzinfo=UTC)

pytestmark = pytest.mark.django_db(transaction=True)


def migrate(targets):
    executor = MigrationExecutor(connection)
    executor.migrate(targets)
    return MigrationExecutor(connection).loader.project_state(targets).apps


def test_existing_accounts_are_verified_from_the_day_they_signed_up():
    old = migrate(BEFORE)
    old.get_model("karaoke", "ParticipantModel").objects.create(
        id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=NOW
    )

    new = migrate(AFTER)

    marie = new.get_model("karaoke", "ParticipantModel").objects.get(pseudo="marie")
    assert marie.verified_at == NOW
    migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
