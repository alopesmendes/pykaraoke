import importlib
import uuid
from datetime import UTC, datetime

import pytest
from django.db import IntegrityError, connection, transaction
from django.db.migrations.executor import MigrationExecutor

BEFORE = [("karaoke", "0010_password_reset_language")]
AFTER = [("karaoke", "0011_guests")]
NOW = datetime(2027, 1, 1, tzinfo=UTC)

pytestmark = pytest.mark.django_db(transaction=True)


def migrate(targets):
    executor = MigrationExecutor(connection)
    executor.migrate(targets)
    return MigrationExecutor(connection).loader.project_state(targets).apps


def test_migration_replaces_unique_pseudo_ci_with_per_role_constraint():
    old = migrate(BEFORE)
    old.get_model("karaoke", "ParticipantModel").objects.create(
        id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=NOW
    )

    new = migrate(AFTER)
    model = new.get_model("karaoke", "ParticipantModel")

    # The old rule refused a guest with a user's pseudo. The new one allows it ...
    model.objects.create(
        id=uuid.uuid4(), fullname="Guest", pseudo="MARIE", created_at=NOW, role="guest"
    )
    # ... and still refuses a second guest with the same pseudo, in any case.
    with pytest.raises(IntegrityError), transaction.atomic():
        model.objects.create(
            id=uuid.uuid4(), fullname="Other", pseudo="marie", created_at=NOW, role="guest"
        )
    migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


def test_migration_stops_when_duplicates_exist():
    # The old constraint forbids duplicates, so it is dropped inside a rolled-back transaction,
    # to plant two users with one pseudo and check that the guard refuses them.
    old = migrate(BEFORE)
    model = old.get_model("karaoke", "ParticipantModel")
    guard = importlib.import_module(
        "adapters.outbound.db.karaoke.migrations.0011_guests"
    ).refuse_duplicate_pseudos

    with transaction.atomic():
        # The constraint is a unique index with this name on both SQLite and PostgreSQL.
        with connection.cursor() as cursor:
            cursor.execute("DROP INDEX unique_pseudo_ci")
        model.objects.create(id=uuid.uuid4(), fullname="Marie", pseudo="marie", created_at=NOW)
        model.objects.create(id=uuid.uuid4(), fullname="Marie 2", pseudo="MARIE", created_at=NOW)

        with pytest.raises(RuntimeError, match="Duplicate pseudos"):
            guard(old, None)
        transaction.set_rollback(True)
