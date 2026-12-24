import threading
import uuid
from datetime import UTC, datetime, timedelta

import pytest
from django.db import connection, connections

from adapters.outbound.db.karaoke.models.participant_model import ParticipantModel
from adapters.outbound.db.karaoke.repositories.verification_code_repository_impl import (
    VerificationCodeRepositoryImpl,
)
from domain.karaoke.entities.verification_channel_entity import VerificationChannel
from domain.karaoke.entities.verification_code_entity import VerificationCode

pytestmark = pytest.mark.django_db

NOW = datetime(2027, 1, 1, 12, 0, tzinfo=UTC)
MINUTE = timedelta(minutes=1)
EMAIL = VerificationChannel.EMAIL
SMS = VerificationChannel.SMS


def add_person(pseudo, *, verified_at=None):
    return ParticipantModel.objects.create(
        id=uuid.uuid4(),
        fullname=pseudo.title(),
        pseudo=pseudo,
        created_at=NOW,
        verified_at=verified_at,
    )


def code_for(person, *, channel=EMAIL, sent_at=NOW, failed_tries=0):
    return VerificationCode(
        participant_id=person.id,
        channel=channel,
        code_hash="h",
        sent_at=sent_at,
        failed_tries=failed_tries,
    )


def test_add_then_list_returns_the_codes_oldest_first():
    repo = VerificationCodeRepositoryImpl()
    marie = add_person("marie")
    earlier = code_for(marie, channel=SMS)
    later = code_for(marie, sent_at=NOW + 2 * MINUTE)
    repo.add(later)
    repo.add(earlier)

    assert repo.list_for(marie.id) == [earlier, later]


def test_list_returns_only_the_codes_of_that_participant():
    repo = VerificationCodeRepositoryImpl()
    marie, ana = add_person("marie"), add_person("ana")
    repo.add(code_for(marie))
    repo.add(code_for(ana))

    assert [c.participant_id for c in repo.list_for(marie.id)] == [marie.id]


def test_count_sent_since_counts_one_channel_for_everyone_and_includes_the_bound():
    repo = VerificationCodeRepositoryImpl()
    marie, ana = add_person("marie"), add_person("ana")
    repo.add(code_for(marie, sent_at=NOW))  # exactly on the bound: counted
    repo.add(code_for(ana, sent_at=NOW + MINUTE))  # another person: counted
    repo.add(code_for(marie, sent_at=NOW - timedelta(seconds=1)))  # too old
    repo.add(code_for(ana, channel=SMS, sent_at=NOW + MINUTE))  # another channel

    assert repo.count_sent_since(EMAIL, NOW) == 2


def test_count_try_gives_exactly_the_limit_and_never_goes_past_it():
    repo = VerificationCodeRepositoryImpl()
    marie = add_person("marie")
    stored = code_for(marie)
    repo.add(stored)

    results = [repo.count_try(stored, limit=3) for _ in range(5)]

    assert results == [True, True, True, False, False]
    assert repo.list_for(marie.id)[0].failed_tries == 3


def test_count_try_touches_only_the_code_it_was_given():
    repo = VerificationCodeRepositoryImpl()
    marie = add_person("marie")
    older, newer = code_for(marie), code_for(marie, sent_at=NOW + 2 * MINUTE)
    repo.add(older)
    repo.add(newer)

    assert repo.count_try(newer, limit=5) is True

    assert [c.failed_tries for c in repo.list_for(marie.id)] == [0, 1]


def test_count_try_on_a_code_that_is_not_stored_changes_nothing():
    marie = add_person("marie")

    assert VerificationCodeRepositoryImpl().count_try(code_for(marie), limit=5) is False


def test_delete_verified_before_removes_old_codes_of_verified_accounts_only():
    repo = VerificationCodeRepositoryImpl()
    ana, bob = add_person("ana", verified_at=NOW), add_person("bob")
    old, recent = NOW - timedelta(days=2), NOW - timedelta(hours=1)
    for person, sent_at in [(ana, old), (ana, recent), (bob, old)]:
        repo.add(code_for(person, sent_at=sent_at))

    repo.delete_verified_before(NOW - timedelta(days=1))

    assert [c.sent_at for c in repo.list_for(ana.id)] == [recent]
    assert [c.sent_at for c in repo.list_for(bob.id)] == [old]


@pytest.mark.django_db(transaction=True)
@pytest.mark.skipif(
    connection.vendor != "postgresql", reason="SQLite locks the whole database on a write"
)
def test_simultaneous_tries_share_the_limit():
    repo = VerificationCodeRepositoryImpl()
    marie = add_person("marie")
    stored = code_for(marie)
    repo.add(stored)
    start = threading.Barrier(20)
    results = []

    def guess():
        try:
            start.wait()
            results.append(repo.count_try(stored, limit=5))
        finally:
            connections.close_all()

    threads = [threading.Thread(target=guess) for _ in range(20)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert results.count(True) == 5
    assert repo.list_for(marie.id)[0].failed_tries == 5
