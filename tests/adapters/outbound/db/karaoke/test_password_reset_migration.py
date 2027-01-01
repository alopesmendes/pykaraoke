import uuid
from datetime import UTC, datetime

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

BEFORE = [("karaoke", "0008_participant_role_token_version")]
AFTER = [("karaoke", "0009_password_reset")]
NOW = datetime(2027, 1, 1, tzinfo=UTC)

pytestmark = pytest.mark.django_db(transaction=True)


def migrate(targets):
    executor = MigrationExecutor(connection)
    executor.migrate(targets)
    return MigrationExecutor(connection).loader.project_state(targets).apps


def test_existing_accounts_keep_their_data_and_get_an_empty_reset_counter():
    old = migrate(BEFORE)
    old.get_model("karaoke", "ParticipantModel").objects.create(
        id=uuid.uuid4(), fullname="Marie Curie", pseudo="marie", created_at=NOW
    )

    new = migrate(AFTER)

    marie = new.get_model("karaoke", "ParticipantModel").objects.get(pseudo="marie")
    assert marie.fullname == "Marie Curie"
    assert marie.reset_window_count == 0
    assert marie.reset_window_started_at is None
    assert marie.reset_last_requested_at is None
    migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())


def test_migration_adds_the_two_tables_and_leaves_the_verification_table_alone():
    old = migrate(BEFORE)
    old_columns = {
        field.name for field in old.get_model("karaoke", "VerificationCodeModel")._meta.fields
    }

    new = migrate(AFTER)

    new_columns = {
        field.name for field in new.get_model("karaoke", "VerificationCodeModel")._meta.fields
    }
    assert new_columns == old_columns
    tables = connection.introspection.table_names()
    assert "karaoke_passwordresetrequestmodel" in tables
    assert "karaoke_passwordresettokenmodel" in tables
    migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())
