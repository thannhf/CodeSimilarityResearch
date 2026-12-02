import hashlib
import json
import os

import pytest

import src.safety.safe_persistence as safe_persistence
from src.safety.persistence_temp import (
    create_owned_temp_file,
    sync_owned_temp_file,
    write_owned_temp_bytes,
)
from src.safety.safe_persistence import (
    CollisionMode,
    PersistenceStatus,
    RecoveryCleanupOutcome,
    SafePersistence,
    TransactionJournalError,
    TransactionJournalRecord,
    TransactionJournalState,
    TransactionRecoveryClassification,
    recover_transaction_journals,
)


def test_persist_bytes_records_terminal_transaction_state(tmp_path):
    destination = tmp_path / "artifact.bin"
    payload = b"durable journal payload"

    result = SafePersistence.persist_bytes(
        destination=destination,
        payload=payload,
        authorized_root=tmp_path,
        collision_mode=CollisionMode.REPLACE,
    )

    report = recover_transaction_journals(tmp_path)

    assert result.commit_state.value == "committed"
    assert result.status in (
        PersistenceStatus.COMMITTED,
        PersistenceStatus.COMMITTED_WITH_WARNINGS,
    )
    assert report.succeeded
    assert len(report.transactions) == 1
    journal_path = next(tmp_path.glob(".safepersist-*.journal.json"))
    journal = safe_persistence._read_transaction_journal(journal_path)
    assert journal.destination == destination
    assert journal.expected_sha256 == hashlib.sha256(payload).hexdigest()
    assert journal.collision_mode is CollisionMode.REPLACE
    assert journal.state is TransactionJournalState.COMMITTED

    persisted = json.loads(journal.journal_path.read_text(encoding="utf-8"))
    assert persisted["transaction_id"] == journal.transaction_id
    assert persisted["destination"] == str(destination)
    assert persisted["expected_sha256"] == journal.expected_sha256
    assert persisted["collision_mode"] == CollisionMode.REPLACE.value
    assert persisted["state"] == TransactionJournalState.COMMITTED.value


def test_recovery_classifies_interrupted_states_conservatively(tmp_path):
    prepared = TransactionJournalRecord(
        transaction_id="a" * 32,
        destination=tmp_path / "prepared.bin",
        expected_sha256=hashlib.sha256(b"prepared").hexdigest(),
        collision_mode=CollisionMode.FAIL_IF_EXISTS,
        state=TransactionJournalState.PREPARED,
    )
    committing = TransactionJournalRecord(
        transaction_id="b" * 32,
        destination=tmp_path / "committing.bin",
        expected_sha256=hashlib.sha256(b"committing").hexdigest(),
        collision_mode=CollisionMode.REPLACE,
        state=TransactionJournalState.COMMITTING,
    )
    safe_persistence._write_transaction_journal(prepared)
    safe_persistence._write_transaction_journal(committing)

    report = recover_transaction_journals(tmp_path)

    assert report.succeeded
    assert [item.recovered_state for item in report.transactions] == [
        TransactionJournalState.NOT_COMMITTED,
        TransactionJournalState.OUTCOME_UNKNOWN,
    ]
    assert report.transactions[0].classification is (
        TransactionRecoveryClassification.PREPARED_ABORTED
    )
    assert report.transactions[1].classification is (
        TransactionRecoveryClassification.COMMITTING_UNKNOWN
    )
    assert committing.journal_path in report.unresolved


def test_interrupted_journal_replace_preserves_previous_snapshot(
    tmp_path,
    monkeypatch,
):
    prepared = TransactionJournalRecord(
        transaction_id="c" * 32,
        destination=tmp_path / "artifact.bin",
        expected_sha256=hashlib.sha256(b"payload").hexdigest(),
        collision_mode=CollisionMode.FAIL_IF_EXISTS,
        state=TransactionJournalState.PREPARED,
    )
    safe_persistence._write_transaction_journal(prepared)
    real_replace = os.replace

    def fail_journal_replace(source, target):
        if target == prepared.journal_path:
            raise OSError("injected crash during journal replacement")
        real_replace(source, target)

    monkeypatch.setattr(os, "replace", fail_journal_replace)

    with pytest.raises(TransactionJournalError):
        safe_persistence._write_transaction_journal(
            prepared.transition(TransactionJournalState.COMMITTING)
        )

    persisted = safe_persistence._read_transaction_journal(
        prepared.journal_path
    )
    assert persisted.state is TransactionJournalState.PREPARED
    monkeypatch.undo()
    orphan = tmp_path / (
        f".safepersist-{prepared.transaction_id}.journal.json.crash.tmp"
    )
    orphan.write_bytes(b"partial state")
    report = recover_transaction_journals(tmp_path)
    assert report.succeeded
    assert report.transactions[0].recovered_state is (
        TransactionJournalState.NOT_COMMITTED
    )
    assert orphan.exists()
    assert orphan in report.orphan_files
    assert any(
        cleanup.path == orphan
        and cleanup.outcome is RecoveryCleanupOutcome.PRESERVED
        for cleanup in report.cleanup_outcomes
    )


def test_journal_failure_before_commit_prevents_destination_change(
    tmp_path,
    monkeypatch,
):
    destination = tmp_path / "artifact.bin"
    calls = []
    real_writer = safe_persistence._write_transaction_journal

    def fail_committing_state(record):
        calls.append(record.state)
        if record.state is TransactionJournalState.COMMITTING:
            raise TransactionJournalError("injected journal failure")
        return real_writer(record)

    monkeypatch.setattr(
        safe_persistence,
        "_write_transaction_journal",
        fail_committing_state,
    )

    result = SafePersistence.persist_bytes(
        destination=destination,
        payload=b"must not commit",
        authorized_root=tmp_path,
        collision_mode=CollisionMode.FAIL_IF_EXISTS,
    )

    assert result.status is PersistenceStatus.FAILED
    assert result.commit_state.value == "not_committed"
    assert not destination.exists()
    assert TransactionJournalState.PREPARED in calls
    assert TransactionJournalState.COMMITTING in calls
    assert TransactionJournalState.NOT_COMMITTED in calls
    recovery_report = recover_transaction_journals(tmp_path)
    assert recovery_report.succeeded
    assert recovery_report.transactions[0].recovered_state is (
        TransactionJournalState.NOT_COMMITTED
    )


def test_verified_prepared_temp_is_cleaned_and_reported(tmp_path):
    destination = tmp_path / "artifact.bin"
    payload = b"owned staged content"
    ownership = create_owned_temp_file(destination)
    write_owned_temp_bytes(ownership, payload)
    sync_owned_temp_file(ownership)
    record = TransactionJournalRecord(
        transaction_id=ownership.transaction_id,
        destination=destination,
        expected_sha256=hashlib.sha256(payload).hexdigest(),
        collision_mode=CollisionMode.FAIL_IF_EXISTS,
        state=TransactionJournalState.PREPARED,
        temp_path=ownership.path,
        temp_identity=ownership.identity,
    )
    safe_persistence._write_transaction_journal(record)
    os.close(ownership.fd)

    report = recover_transaction_journals(tmp_path)

    assert report.succeeded
    assert not ownership.path.exists()
    assert report.transactions[0].recovered_state is (
        TransactionJournalState.NOT_COMMITTED
    )
    assert any(
        cleanup.path == ownership.path
        and cleanup.outcome is RecoveryCleanupOutcome.CLEANED
        for cleanup in report.cleanup_outcomes
    )


def test_unowned_artifact_and_journal_temps_are_preserved(tmp_path):
    artifact_temp = tmp_path / f".safepersist-{'e' * 32}-0.tmp"
    journal_temp = tmp_path / (
        f".safepersist-{'f' * 32}.journal.json.crash.tmp"
    )
    artifact_temp.write_bytes(b"possibly owned")
    journal_temp.write_bytes(b'{"possibly":"partial"}')
    original_artifact = artifact_temp.read_bytes()
    original_journal = journal_temp.read_bytes()

    report = recover_transaction_journals(tmp_path)

    assert report.succeeded
    assert set(report.orphan_files) == {artifact_temp, journal_temp}
    assert artifact_temp.read_bytes() == original_artifact
    assert journal_temp.read_bytes() == original_journal
    assert set(report.unresolved) == {artifact_temp, journal_temp}
    assert all(
        item.outcome is RecoveryCleanupOutcome.PRESERVED
        for item in report.cleanup_outcomes
    )


def test_temp_with_mismatched_persisted_identity_is_preserved(tmp_path):
    destination = tmp_path / "artifact.bin"
    payload = b"temp identity mismatch"
    transaction_id = "1" * 32
    temp_path = tmp_path / f".safepersist-{transaction_id}-0.tmp"
    temp_path.write_bytes(payload)
    actual = os.lstat(temp_path)
    record = TransactionJournalRecord(
        transaction_id=transaction_id,
        destination=destination,
        expected_sha256=hashlib.sha256(payload).hexdigest(),
        collision_mode=CollisionMode.REPLACE,
        state=TransactionJournalState.PREPARED,
        temp_path=temp_path,
        temp_identity=(actual.st_dev + 1, actual.st_ino),
    )
    safe_persistence._write_transaction_journal(record)

    report = recover_transaction_journals(tmp_path)

    assert temp_path.exists()
    assert temp_path in report.unresolved
    assert any(
        cleanup.path == temp_path
        and cleanup.outcome is RecoveryCleanupOutcome.PRESERVED
        and "identity" in cleanup.reason
        for cleanup in report.cleanup_outcomes
    )


def test_commit_then_terminal_journal_failure_recovers_as_unknown(
    tmp_path,
    monkeypatch,
):
    destination = tmp_path / "artifact.bin"
    payload = b"committed before journal update"
    real_writer = safe_persistence._write_transaction_journal

    def fail_terminal_commit(record):
        if record.state is TransactionJournalState.COMMITTED:
            raise TransactionJournalError("simulated process interruption")
        return real_writer(record)

    monkeypatch.setattr(
        safe_persistence,
        "_write_transaction_journal",
        fail_terminal_commit,
    )

    result = SafePersistence.persist_bytes(
        destination=destination,
        payload=payload,
        authorized_root=tmp_path,
        collision_mode=CollisionMode.REPLACE,
    )
    assert result.commit_state.value == "committed"
    assert destination.read_bytes() == payload

    monkeypatch.undo()
    report = recover_transaction_journals(tmp_path)
    assert report.succeeded
    assert len(report.transactions) == 1
    assert report.transactions[0].previous_state is (
        TransactionJournalState.COMMITTING
    )
    assert report.transactions[0].recovered_state is (
        TransactionJournalState.OUTCOME_UNKNOWN
    )
    assert report.transactions[0].classification is (
        TransactionRecoveryClassification.COMMITTING_UNKNOWN
    )
    assert report.transactions[0].journal_path in report.unresolved
    assert destination.read_bytes() == payload

    retry = SafePersistence.persist_bytes(
        destination=destination,
        payload=b"must not replace unresolved output",
        authorized_root=tmp_path,
        collision_mode=CollisionMode.REPLACE,
    )
    assert retry.status is PersistenceStatus.FAILED
    assert "refusing automatic retry" in retry.primary_error
    assert destination.read_bytes() == payload


def test_existing_destination_hash_does_not_infer_commit(tmp_path):
    destination = tmp_path / "artifact.bin"
    payload = b"same hash is not commit evidence"
    destination.write_bytes(payload)
    record = TransactionJournalRecord(
        transaction_id="9" * 32,
        destination=destination,
        expected_sha256=hashlib.sha256(payload).hexdigest(),
        collision_mode=CollisionMode.FAIL_IF_EXISTS,
        state=TransactionJournalState.COMMITTING,
    )
    safe_persistence._write_transaction_journal(record)

    report = recover_transaction_journals(tmp_path)

    assert report.transactions[0].recovered_state is (
        TransactionJournalState.OUTCOME_UNKNOWN
    )
    assert destination.read_bytes() == payload
    assert (
        safe_persistence._read_transaction_journal(record.journal_path).state
        is TransactionJournalState.OUTCOME_UNKNOWN
    )
    second_report = recover_transaction_journals(tmp_path)
    assert second_report.transactions[0].previous_state is (
        TransactionJournalState.OUTCOME_UNKNOWN
    )
    assert second_report.transactions[0].recovered_state is (
        TransactionJournalState.OUTCOME_UNKNOWN
    )


def test_corrupt_journal_fails_closed_and_blocks_writer(tmp_path):
    destination = tmp_path / "new.bin"
    corrupt_path = tmp_path / (
        f".safepersist-{'8' * 32}.journal.json"
    )
    orphan_temp = tmp_path / f".safepersist-{'7' * 32}-0.tmp"
    corrupt_path.write_text("{truncated", encoding="utf-8")
    orphan_temp.write_bytes(b"orphan")

    report = recover_transaction_journals(tmp_path)
    assert not report.succeeded
    assert corrupt_path in report.unresolved
    assert orphan_temp in report.unresolved
    assert corrupt_path.read_text(encoding="utf-8") == "{truncated"
    assert orphan_temp.read_bytes() == b"orphan"

    result = SafePersistence.persist_bytes(
        destination=destination,
        payload=b"must not start",
        authorized_root=tmp_path,
        collision_mode=CollisionMode.FAIL_IF_EXISTS,
    )
    assert result.status is PersistenceStatus.FAILED
    assert result.recovery_report is not None
    assert not result.recovery_report.succeeded
    assert not destination.exists()
    assert orphan_temp.read_bytes() == b"orphan"


def test_recovery_state_write_failure_blocks_writer_and_preserves_files(
    tmp_path,
    monkeypatch,
):
    record = TransactionJournalRecord(
        transaction_id="5" * 32,
        destination=tmp_path / "abandoned.bin",
        expected_sha256=hashlib.sha256(b"payload").hexdigest(),
        collision_mode=CollisionMode.REPLACE,
        state=TransactionJournalState.PREPARED,
    )
    safe_persistence._write_transaction_journal(record)
    orphan = tmp_path / f".safepersist-{'4' * 32}-0.tmp"
    orphan.write_bytes(b"unverified artifact temp")
    original_bytes = orphan.read_bytes()
    real_writer = safe_persistence._write_transaction_journal

    def fail_recovery_update(updated_record):
        if updated_record.transaction_id == record.transaction_id:
            raise TransactionJournalError("injected recovery state failure")
        return real_writer(updated_record)

    monkeypatch.setattr(
        safe_persistence,
        "_write_transaction_journal",
        fail_recovery_update,
    )

    report = recover_transaction_journals(tmp_path)
    assert not report.succeeded
    assert record.journal_path in report.unresolved
    assert orphan in report.unresolved
    assert orphan.read_bytes() == original_bytes
    assert safe_persistence._read_transaction_journal(
        record.journal_path
    ).state is TransactionJournalState.PREPARED

    destination = tmp_path / "must-not-start.bin"
    result = SafePersistence.persist_bytes(
        destination=destination,
        payload=b"blocked by recovery",
        authorized_root=tmp_path,
        collision_mode=CollisionMode.FAIL_IF_EXISTS,
    )
    assert result.status is PersistenceStatus.FAILED
    assert result.recovery_report is not None
    assert not result.recovery_report.succeeded
    assert not destination.exists()
    assert orphan.read_bytes() == original_bytes


def test_writer_runs_recovery_before_creating_temp(
    tmp_path,
    monkeypatch,
):
    prepared = TransactionJournalRecord(
        transaction_id="6" * 32,
        destination=tmp_path / "abandoned.bin",
        expected_sha256=hashlib.sha256(b"old").hexdigest(),
        collision_mode=CollisionMode.FAIL_IF_EXISTS,
        state=TransactionJournalState.PREPARED,
    )
    safe_persistence._write_transaction_journal(prepared)
    events = []
    real_recover = safe_persistence._recover_transaction_journals_locked
    real_create = safe_persistence.create_owned_temp_file

    def tracked_recovery(directory):
        events.append("recovery")
        return real_recover(directory)

    def tracked_create(destination):
        events.append("writer")
        return real_create(destination)

    monkeypatch.setattr(
        safe_persistence,
        "_recover_transaction_journals_locked",
        tracked_recovery,
    )
    monkeypatch.setattr(
        safe_persistence,
        "create_owned_temp_file",
        tracked_create,
    )

    result = SafePersistence.persist_bytes(
        destination=tmp_path / "new.bin",
        payload=b"new",
        authorized_root=tmp_path,
        collision_mode=CollisionMode.FAIL_IF_EXISTS,
    )

    assert result.commit_state.value == "committed"
    assert events.index("recovery") < events.index("writer")
    assert safe_persistence._read_transaction_journal(
        prepared.journal_path
    ).state is TransactionJournalState.NOT_COMMITTED


def test_journal_state_machine_rejects_terminal_replay(tmp_path):
    record = TransactionJournalRecord(
        transaction_id="d" * 32,
        destination=tmp_path / "artifact.bin",
        expected_sha256=hashlib.sha256(b"payload").hexdigest(),
        collision_mode=CollisionMode.REPLACE,
        state=TransactionJournalState.COMMITTED,
    )

    with pytest.raises(
        ValueError,
        match="Invalid transaction journal transition",
    ):
        record.transition(TransactionJournalState.COMMITTING)
