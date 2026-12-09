from __future__ import annotations
import hashlib
import hmac
import json
import os
import stat
import tempfile
import threading
from contextlib import contextmanager
from dataclasses import dataclass, replace as dataclass_replace
from enum import Enum
from pathlib import Path
from typing import Iterator, Protocol

if os.name == "nt":
    import msvcrt
else:
    import fcntl

from src.safety.persistence_temp import (
    create_owned_temp_file,
    write_owned_temp_bytes,
    sync_owned_temp_file,
    evaluate_pre_commit_gate,
    commit_owned_temp_file,
    cleanup_owned_temp_file,
    TempCleanupOutcome,
    TempWriteError,
    OwnershipVerificationState,
    AtomicCommitMode,
    AtomicCommitOutcome,
    PreCommitDenialReason,
    PreCommitGateResult,
    TempSyncError,
    DirectorySyncState,
    sync_committed_directory,
)
from src.safety.path_safety import (
    PathSafety,
    WriteTargetValidationError,
)

class CollisionMode(Enum):
    FAIL_IF_EXISTS = "fail_if_exists"
    REPLACE = "replace"


class TransactionJournalState(Enum):
    PREPARED = "PREPARED"
    COMMITTING = "COMMITTING"
    COMMITTED = "COMMITTED"
    NOT_COMMITTED = "NOT_COMMITTED"
    OUTCOME_UNKNOWN = "OUTCOME_UNKNOWN"


_JOURNAL_TRANSITIONS = {
    TransactionJournalState.PREPARED: frozenset(
        (
            TransactionJournalState.COMMITTING,
            TransactionJournalState.NOT_COMMITTED,
        )
    ),
    TransactionJournalState.COMMITTING: frozenset(
        (
            TransactionJournalState.COMMITTED,
            TransactionJournalState.NOT_COMMITTED,
            TransactionJournalState.OUTCOME_UNKNOWN,
        )
    ),
    TransactionJournalState.COMMITTED: frozenset(),
    TransactionJournalState.NOT_COMMITTED: frozenset(),
    TransactionJournalState.OUTCOME_UNKNOWN: frozenset(),
}


class TransactionJournalError(Exception):
    """Raised when a transaction journal cannot be safely persisted."""


@dataclass(frozen=True)
class TransactionJournalRecord:
    transaction_id: str
    destination: Path
    expected_sha256: str
    collision_mode: CollisionMode
    state: TransactionJournalState
    temp_path: Path | None = None
    temp_identity: tuple[int, int] | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.transaction_id, str)
            or len(self.transaction_id) != 32
            or any(
                character not in "0123456789abcdef"
                for character in self.transaction_id
            )
        ):
            raise ValueError("transaction_id must be a lowercase UUID hex.")

        if not isinstance(self.destination, Path):
            raise TypeError("destination must be a Path.")

        if not self.destination.is_absolute():
            raise ValueError("destination must be absolute.")

        if (
            not isinstance(self.expected_sha256, str)
            or len(self.expected_sha256) != 64
            or any(
                character not in "0123456789abcdef"
                for character in self.expected_sha256
            )
        ):
            raise ValueError("expected_sha256 must be a lowercase SHA-256.")

        if not isinstance(self.collision_mode, CollisionMode):
            raise TypeError("collision_mode must be CollisionMode.")

        if not isinstance(self.state, TransactionJournalState):
            raise TypeError("state must be TransactionJournalState.")

        if (self.temp_path is None) != (self.temp_identity is None):
            raise ValueError(
                "temp_path and temp_identity must be provided together."
            )

        if self.temp_path is not None:
            if not isinstance(self.temp_path, Path):
                raise TypeError("temp_path must be a Path.")
            temp_name = self.temp_path.name
            transaction_prefix = f".safepersist-{self.transaction_id}-"
            if (
                not self.temp_path.is_absolute()
                or self.temp_path.parent != self.destination.parent
                or not temp_name.startswith(transaction_prefix)
                or not temp_name.endswith(".tmp")
                or not temp_name[
                    len(transaction_prefix) : -len(".tmp")
                ].isdecimal()
            ):
                raise ValueError(
                    "temp_path must be this transaction's sibling temp file."
                )

        if self.temp_identity is not None:
            if (
                not isinstance(self.temp_identity, tuple)
                or len(self.temp_identity) != 2
                or any(
                    isinstance(value, bool)
                    or not isinstance(value, int)
                    or value < 0
                    for value in self.temp_identity
                )
            ):
                raise ValueError("temp_identity must be a device/inode pair.")

    @property
    def journal_path(self) -> Path:
        return self.destination.parent / (
            f".safepersist-{self.transaction_id}.journal.json"
        )

    def transition(
        self,
        next_state: TransactionJournalState,
    ) -> TransactionJournalRecord:
        if not isinstance(next_state, TransactionJournalState):
            raise TypeError("next_state must be TransactionJournalState.")

        if next_state not in _JOURNAL_TRANSITIONS[self.state]:
            raise ValueError(
                f"Invalid transaction journal transition: "
                f"{self.state.value} -> {next_state.value}."
            )

        return TransactionJournalRecord(
            transaction_id=self.transaction_id,
            destination=self.destination,
            expected_sha256=self.expected_sha256,
            collision_mode=self.collision_mode,
            state=next_state,
            temp_path=self.temp_path,
            temp_identity=self.temp_identity,
        )

    def _to_json_bytes(self) -> bytes:
        record = {
            "schema_version": 2,
            "transaction_id": self.transaction_id,
            "destination": str(self.destination),
            "expected_sha256": self.expected_sha256,
            "collision_mode": self.collision_mode.value,
            "state": self.state.value,
            "temp_path": (
                str(self.temp_path)
                if self.temp_path is not None
                else None
            ),
            "temp_identity": (
                list(self.temp_identity)
                if self.temp_identity is not None
                else None
            ),
        }
        return json.dumps(
            record,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")


def _write_transaction_journal(
    record: TransactionJournalRecord,
) -> tuple[str, ...]:
    """Atomically replace a journal snapshot and sync its parent if supported."""
    journal_path = record.journal_path
    temp_path: Path | None = None
    descriptor: int | None = None

    try:
        descriptor, temp_name = tempfile.mkstemp(
            prefix=f".{journal_path.name}.",
            suffix=".tmp",
            dir=journal_path.parent,
        )
        temp_path = Path(temp_name)

        with os.fdopen(descriptor, "wb") as stream:
            descriptor = None
            stream.write(record._to_json_bytes())
            stream.flush()
            os.fsync(stream.fileno())

        os.replace(temp_path, journal_path)
        temp_path = None

        directory_sync = sync_committed_directory(journal_path)
        if directory_sync.state is DirectorySyncState.FAILED:
            raise TransactionJournalError(
                directory_sync.error or "Journal directory sync failed."
            )

        if directory_sync.state is DirectorySyncState.UNSUPPORTED:
            return (
                "Transaction journal directory sync is unsupported: "
                f"{directory_sync.error or 'platform limitation.'}",
            )

        return ()

    except TransactionJournalError:
        raise
    except OSError as exc:
        raise TransactionJournalError(
            f"Failed to persist transaction journal "
            f"{journal_path}: {exc}"
        ) from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)

        if temp_path is not None:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError as exc:
                raise TransactionJournalError(
                    f"Failed to remove incomplete journal temp "
                    f"{temp_path}: {exc}"
                ) from exc


def _read_transaction_journal(
    journal_path: Path,
) -> TransactionJournalRecord:
    descriptor: int | None = None
    try:
        path_stat = os.lstat(journal_path)
        if not stat.S_ISREG(path_stat.st_mode):
            raise ValueError("Journal path is not a regular file.")

        descriptor = os.open(
            journal_path,
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0),
        )
        opened_stat = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened_stat.st_mode)
            or (path_stat.st_dev, path_stat.st_ino)
            != (opened_stat.st_dev, opened_stat.st_ino)
        ):
            raise ValueError("Journal file identity is not verified.")

        journal_bytes = bytearray()
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            journal_bytes.extend(chunk)
        payload = json.loads(journal_bytes.decode("utf-8"))
        schema_version = payload.get("schema_version") if isinstance(
            payload,
            dict,
        ) else None
        if (
            not isinstance(payload, dict)
            or type(schema_version) is not int
            or schema_version not in (1, 2)
        ):
            raise ValueError("Unsupported transaction journal schema.")

        temp_path = None
        temp_identity = None
        if schema_version == 2:
            temp_path_value = payload["temp_path"]
            temp_identity_value = payload["temp_identity"]
            if temp_path_value is not None:
                temp_path = Path(temp_path_value)
            if temp_identity_value is not None:
                if not isinstance(temp_identity_value, list):
                    raise ValueError("Invalid temp identity.")
                temp_identity = tuple(temp_identity_value)

        record = TransactionJournalRecord(
            transaction_id=payload["transaction_id"],
            destination=Path(payload["destination"]),
            expected_sha256=payload["expected_sha256"],
            collision_mode=CollisionMode(payload["collision_mode"]),
            state=TransactionJournalState(payload["state"]),
            temp_path=temp_path,
            temp_identity=temp_identity,
        )
    except (
        OSError,
        UnicodeError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError,
    ) as exc:
        raise TransactionJournalError(
            f"Invalid transaction journal {journal_path}: {exc}"
        ) from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)

    if record.journal_path != journal_path:
        raise TransactionJournalError(
            f"Transaction journal identity does not match {journal_path}."
        )

    return record


class TransactionRecoveryClassification(Enum):
    PREPARED_ABORTED = "prepared_aborted"
    COMMITTING_UNKNOWN = "committing_unknown"
    TERMINAL_RETAINED = "terminal_retained"
    NOT_PROCESSED = "not_processed"


class RecoveryCleanupOutcome(Enum):
    CLEANED = "cleaned"
    PRESERVED = "preserved"
    NOT_FOUND = "not_found"
    FAILED = "failed"


@dataclass(frozen=True)
class TransactionRecoveryDiagnostic:
    transaction_id: str
    journal_path: Path
    destination: Path
    previous_state: TransactionJournalState
    recovered_state: TransactionJournalState
    classification: TransactionRecoveryClassification


@dataclass(frozen=True)
class RecoveryCleanupDiagnostic:
    path: Path
    outcome: RecoveryCleanupOutcome
    reason: str | None = None


@dataclass(frozen=True)
class PersistenceRecoveryReport:
    directory: Path
    transactions: tuple[TransactionRecoveryDiagnostic, ...]
    orphan_files: tuple[Path, ...]
    cleanup_outcomes: tuple[RecoveryCleanupDiagnostic, ...]
    unresolved: tuple[Path, ...]
    error: str | None = None

    @property
    def succeeded(self) -> bool:
        return self.error is None


_PERSISTENCE_DIRECTORY_LOCK = threading.RLock()
_PERSISTENCE_LOCK_FILENAME = ".safepersist-writer.lock"


@contextmanager
def _exclusive_directory_transaction_lock(
    directory: Path,
) -> Iterator[None]:
    with _PERSISTENCE_DIRECTORY_LOCK:
        lock_path = directory / _PERSISTENCE_LOCK_FILENAME
        descriptor = os.open(
            lock_path,
            os.O_CREAT
            | os.O_RDWR
            | getattr(os, "O_NOFOLLOW", 0),
            0o600,
        )
        try:
            path_stat = os.lstat(lock_path)
            lock_stat = os.fstat(descriptor)
            if (
                not stat.S_ISREG(path_stat.st_mode)
                or not stat.S_ISREG(lock_stat.st_mode)
                or (path_stat.st_dev, path_stat.st_ino)
                != (lock_stat.st_dev, lock_stat.st_ino)
            ):
                raise OSError("Persistence lock identity is not verified.")

            if os.name == "nt":
                if lock_stat.st_size == 0:
                    os.write(descriptor, b"\0")
                os.lseek(descriptor, 0, os.SEEK_SET)
                msvcrt.locking(descriptor, msvcrt.LK_LOCK, 1)
            else:
                fcntl.flock(descriptor, fcntl.LOCK_EX)
            yield
        finally:
            os.close(descriptor)


def _temp_identity(path: Path) -> tuple[int, int]:
    file_stat = os.lstat(path)
    if not stat.S_ISREG(file_stat.st_mode):
        raise OSError(f"Temp path is not a regular file: {path}")
    return file_stat.st_dev, file_stat.st_ino


def _verify_journaled_temp(
    record: TransactionJournalRecord,
) -> tuple[bool, str]:
    path = record.temp_path
    expected_identity = record.temp_identity
    if path is None or expected_identity is None:
        return False, "Journal has no persisted temp ownership evidence."

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    descriptor: int | None = None
    try:
        path_identity = _temp_identity(path)
        if path_identity != expected_identity:
            return False, "Temp file identity differs from journal evidence."

        descriptor = os.open(path, flags)
        opened_stat = os.fstat(descriptor)
        opened_identity = (opened_stat.st_dev, opened_stat.st_ino)
        if (
            not stat.S_ISREG(opened_stat.st_mode)
            or opened_identity != expected_identity
        ):
            return False, "Opened temp file identity is not verified."

        digest = hashlib.sha256()
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)

        final_stat = os.fstat(descriptor)
        if (final_stat.st_dev, final_stat.st_ino) != expected_identity:
            return False, "Temp file identity changed while hashing."

        if not hmac.compare_digest(
            digest.hexdigest(),
            record.expected_sha256,
        ):
            return False, "Temp content does not match expected SHA-256."

        if _temp_identity(path) != expected_identity:
            return False, "Temp path changed while verifying ownership."

        return True, "Temp ownership, identity, and content verified."
    except FileNotFoundError:
        return False, "Temp file no longer exists."
    except OSError as exc:
        return False, f"Temp verification failed: {exc}"
    finally:
        if descriptor is not None:
            os.close(descriptor)


def _recovery_file_paths(
    directory: Path,
) -> tuple[tuple[Path, ...], tuple[Path, ...], tuple[Path, ...]]:
    journal_paths = tuple(
        sorted(directory.glob(".safepersist-*.journal.json"))
    )
    journal_temps = tuple(
        sorted(directory.glob(".safepersist-*.journal.json.*.tmp"))
    )
    artifact_temps = tuple(
        sorted(directory.glob(".safepersist-*.tmp"))
    )
    return journal_paths, journal_temps, artifact_temps


def _failed_recovery_report(
    directory: Path,
    *,
    error: str,
    journal_paths: tuple[Path, ...] = (),
    orphan_files: tuple[Path, ...] = (),
    transactions: tuple[TransactionRecoveryDiagnostic, ...] = (),
    cleanup_outcomes: tuple[RecoveryCleanupDiagnostic, ...] = (),
) -> PersistenceRecoveryReport:
    unresolved = tuple(dict.fromkeys((*journal_paths, *orphan_files)))
    return PersistenceRecoveryReport(
        directory=directory,
        transactions=transactions,
        orphan_files=orphan_files,
        cleanup_outcomes=cleanup_outcomes,
        unresolved=unresolved,
        error=error,
    )


def _recover_transaction_journals_locked(
    directory: Path,
) -> PersistenceRecoveryReport:
    try:
        journal_paths, journal_temps, artifact_temps = (
            _recovery_file_paths(directory)
        )
    except OSError as exc:
        return _failed_recovery_report(
            directory,
            error=f"Could not scan persistence recovery directory: {exc}",
        )

    orphan_files = tuple(sorted((*journal_temps, *artifact_temps)))
    records: list[TransactionJournalRecord] = []
    invalid_journals: list[str] = []
    for journal_path in journal_paths:
        try:
            record = _read_transaction_journal(journal_path)
            if record.destination.parent != directory:
                raise TransactionJournalError(
                    f"Journal destination is outside recovery directory: "
                    f"{journal_path}"
                )
            records.append(record)
        except (OSError, TransactionJournalError) as exc:
            invalid_journals.append(str(exc))

    if invalid_journals:
        not_processed = tuple(
            TransactionRecoveryDiagnostic(
                transaction_id=record.transaction_id,
                journal_path=record.journal_path,
                destination=record.destination,
                previous_state=record.state,
                recovered_state=record.state,
                classification=(
                    TransactionRecoveryClassification.NOT_PROCESSED
                ),
            )
            for record in records
        )
        preserved = tuple(
            RecoveryCleanupDiagnostic(
                path=path,
                outcome=RecoveryCleanupOutcome.PRESERVED,
                reason="Recovery failed closed; file was not modified.",
            )
            for path in orphan_files
        )
        return _failed_recovery_report(
            directory,
            error="; ".join(invalid_journals),
            journal_paths=journal_paths,
            orphan_files=orphan_files,
            transactions=not_processed,
            cleanup_outcomes=preserved,
        )

    transitions: list[tuple[TransactionJournalRecord, TransactionJournalRecord]] = []
    diagnostics: list[TransactionRecoveryDiagnostic] = []
    for record in records:
        if record.state is TransactionJournalState.PREPARED:
            recovered = record.transition(
                TransactionJournalState.NOT_COMMITTED
            )
            classification = (
                TransactionRecoveryClassification.PREPARED_ABORTED
            )
        elif record.state is TransactionJournalState.COMMITTING:
            recovered = record.transition(
                TransactionJournalState.OUTCOME_UNKNOWN
            )
            classification = (
                TransactionRecoveryClassification.COMMITTING_UNKNOWN
            )
        else:
            recovered = record
            classification = (
                TransactionRecoveryClassification.TERMINAL_RETAINED
            )
        transitions.append((record, recovered))
        diagnostics.append(
            TransactionRecoveryDiagnostic(
                transaction_id=record.transaction_id,
                journal_path=record.journal_path,
                destination=record.destination,
                previous_state=record.state,
                recovered_state=recovered.state,
                classification=classification,
            )
        )

    for index, (previous, recovered) in enumerate(transitions):
        if previous.state is recovered.state:
            continue
        try:
            _write_transaction_journal(recovered)
        except TransactionJournalError as exc:
            failed_update = TransactionRecoveryDiagnostic(
                transaction_id=previous.transaction_id,
                journal_path=previous.journal_path,
                destination=previous.destination,
                previous_state=previous.state,
                recovered_state=previous.state,
                classification=(
                    TransactionRecoveryClassification.NOT_PROCESSED
                ),
            )
            not_processed = tuple(
                TransactionRecoveryDiagnostic(
                    transaction_id=record.transaction_id,
                    journal_path=record.journal_path,
                    destination=record.destination,
                    previous_state=record.state,
                    recovered_state=record.state,
                    classification=(
                        TransactionRecoveryClassification.NOT_PROCESSED
                    ),
                )
                for record, _ in transitions[index + 1 :]
            )
            preserved = tuple(
                RecoveryCleanupDiagnostic(
                    path=path,
                    outcome=RecoveryCleanupOutcome.PRESERVED,
                    reason="Recovery failed closed; file was not modified.",
                )
                for path in orphan_files
            )
            return _failed_recovery_report(
                directory,
                error=str(exc),
                journal_paths=tuple(
                    record.journal_path
                    for record, _ in transitions[index:]
                ),
                orphan_files=orphan_files,
                transactions=(
                    *diagnostics[:index],
                    failed_update,
                    *not_processed,
                ),
                cleanup_outcomes=preserved,
            )

    record_by_temp_name = {
        record.temp_path: recovered
        for (_, recovered) in transitions
        if recovered.temp_path is not None
    }
    cleanup_outcomes: list[RecoveryCleanupDiagnostic] = []
    unresolved: list[Path] = [
        recovered.journal_path
        for _, recovered in transitions
        if recovered.state is TransactionJournalState.OUTCOME_UNKNOWN
    ]
    unresolved_orphans: list[Path] = list(journal_temps)

    for path in journal_temps:
        cleanup_outcomes.append(
            RecoveryCleanupDiagnostic(
                path=path,
                outcome=RecoveryCleanupOutcome.PRESERVED,
                reason="Journal temp has no committed ownership record.",
            )
        )
        unresolved.append(path)

    found_artifacts = set(artifact_temps)
    for record, recovered in transitions:
        if record.temp_path is not None and record.temp_path not in found_artifacts:
            cleanup_outcomes.append(
                RecoveryCleanupDiagnostic(
                    path=record.temp_path,
                    outcome=RecoveryCleanupOutcome.NOT_FOUND,
                    reason="Journaled artifact temp is absent.",
                )
            )

    for path in artifact_temps:
        matching_record = record_by_temp_name.get(path)
        if matching_record is None:
            unresolved_orphans.append(path)
            cleanup_outcomes.append(
                RecoveryCleanupDiagnostic(
                    path=path,
                    outcome=RecoveryCleanupOutcome.PRESERVED,
                    reason="No journal proves ownership of this artifact temp.",
                )
            )
            unresolved.append(path)
            continue

        if matching_record.state is TransactionJournalState.OUTCOME_UNKNOWN:
            cleanup_outcomes.append(
                RecoveryCleanupDiagnostic(
                    path=path,
                    outcome=RecoveryCleanupOutcome.PRESERVED,
                    reason="Transaction outcome is unknown.",
                )
            )
            unresolved.append(path)
            continue

        try:
            verified, reason = _verify_journaled_temp(matching_record)
        except OSError as exc:
            verified = False
            reason = f"Temp verification failed closed: {exc}"
        if not verified:
            cleanup_outcomes.append(
                RecoveryCleanupDiagnostic(
                    path=path,
                    outcome=RecoveryCleanupOutcome.PRESERVED,
                    reason=reason,
                )
            )
            unresolved.append(path)
            continue

        try:
            if _temp_identity(path) != matching_record.temp_identity:
                raise OSError("Temp path identity changed before cleanup.")
            path.unlink()
            cleanup_outcomes.append(
                RecoveryCleanupDiagnostic(
                    path=path,
                    outcome=RecoveryCleanupOutcome.CLEANED,
                    reason=reason,
                )
            )
        except OSError as exc:
            cleanup_outcomes.append(
                RecoveryCleanupDiagnostic(
                    path=path,
                    outcome=RecoveryCleanupOutcome.FAILED,
                    reason=f"Verified temp cleanup failed: {exc}",
                )
            )
            unresolved.append(path)

    return PersistenceRecoveryReport(
        directory=directory,
        transactions=tuple(diagnostics),
        orphan_files=tuple(dict.fromkeys(unresolved_orphans)),
        cleanup_outcomes=tuple(cleanup_outcomes),
        unresolved=tuple(dict.fromkeys(unresolved)),
        error=(
            "One or more verified temp cleanup operations failed."
            if any(
                outcome.outcome is RecoveryCleanupOutcome.FAILED
                for outcome in cleanup_outcomes
            )
            else None
        ),
    )


def recover_transaction_journals(
    directory: Path,
) -> PersistenceRecoveryReport:
    """Reconcile journals under the directory's writer lock."""
    if not isinstance(directory, Path):
        raise TypeError("directory must be a Path.")
    if not directory.is_absolute():
        raise ValueError("directory must be absolute.")
    if not directory.exists():
        return PersistenceRecoveryReport(
            directory=directory,
            transactions=(),
            orphan_files=(),
            cleanup_outcomes=(),
            unresolved=(),
        )
    if not directory.is_dir():
        raise ValueError("directory must identify a directory.")

    try:
        with _exclusive_directory_transaction_lock(directory):
            return _recover_transaction_journals_locked(directory)
    except OSError as exc:
        return _failed_recovery_report(
            directory,
            error=f"Could not acquire recovery lock: {exc}",
        )


class CommitState(Enum):
    NOT_COMMITTED = "not_committed"
    COMMITTED = "committed"
    OUTCOME_UNKNOWN = "outcome_unknown"


class VerificationState(Enum):
    NOT_REQUIRED = "not_required"
    NOT_RUN = "not_run"
    PASSED = "passed"
    FAILED = "failed"


class CleanupState(Enum):
    NOT_NEEDED = "not_needed"
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    PRESERVED = "preserved"


class DurabilityState(Enum):
    NOT_REQUESTED = "not_requested"
    DATA_SYNCED = "data_synced"
    DIRECTORY_SYNCED = "directory_synced"
    PARTIAL = "partial"
    FAILED = "failed"
    UNKNOWN = "unknown"


class PersistenceStatus(Enum):
    COMMITTED = "committed"
    COMMITTED_WITH_WARNINGS = "committed_with_warnings"
    REJECTED = "rejected"
    FAILED = "failed"
    VERIFY_FAILED = "verify_failed"
    COMMIT_UNKNOWN = "commit_unknown"


@dataclass(frozen=True)
class PersistenceResult:
    status: PersistenceStatus
    destination: Path

    temp_path: Path | None

    commit_state: CommitState
    verification_state: VerificationState
    cleanup_state: CleanupState
    durability_state: DurabilityState

    bytes_written: int
    verified: bool

    primary_error: str | None
    secondary_errors: tuple[str, ...]
    recovery_report: PersistenceRecoveryReport | None = None

    def __post_init__(self) -> None:
        if type(self.bytes_written) is not int or self.bytes_written < 0:
            raise ValueError("bytes_written must be a non-negative integer.")

        if type(self.verified) is not bool:
            raise TypeError("verified must be bool.")

        if self.verified and (
            self.verification_state is not VerificationState.PASSED
        ):
            raise ValueError(
                "verified requires verification_state PASSED."
            )

        if self.verification_state is VerificationState.PASSED:
            if self.commit_state is not CommitState.COMMITTED:
                raise ValueError(
                    "Verification PASSED requires a committed artifact."
                )

            if not self.verified:
                raise ValueError(
                    "Verification PASSED requires verified=True."
                )

        if (
            self.verification_state is VerificationState.FAILED
            and self.verified
        ):
            raise ValueError(
                "Verification FAILED cannot have verified=True."
            )

        if self.status is PersistenceStatus.COMMITTED:
            if self.commit_state is not CommitState.COMMITTED:
                raise ValueError(
                    "COMMITTED status requires COMMITTED commit_state."
                )

            if self.cleanup_state not in (
                CleanupState.SUCCEEDED,
                CleanupState.NOT_NEEDED,
            ):
                raise ValueError(
                    "COMMITTED status requires completed cleanup."
                )

        if self.status is PersistenceStatus.COMMITTED_WITH_WARNINGS:
            if self.commit_state is not CommitState.COMMITTED:
                raise ValueError(
                    "COMMITTED_WITH_WARNINGS requires COMMITTED commit_state."
                )

            if (
                self.cleanup_state is not CleanupState.FAILED
                and not self.secondary_errors
            ):
                raise ValueError(
                    "COMMITTED_WITH_WARNINGS requires a cleanup failure "
                    "or at least one secondary error."
                )

        if self.status is PersistenceStatus.VERIFY_FAILED:
            if self.verification_state is not VerificationState.FAILED:
                raise ValueError(
                    "VERIFY_FAILED requires failed verification."
                )

        # if self.status is PersistenceStatus.FAILED:
        #     if self.verification_state is VerificationState.PASSED:
        #         raise ValueError(
        #             "FAILED status cannot have PASSED verification."
        #         )

        #     if self.verified:
        #         raise ValueError(
        #             "FAILED status cannot be verified."
        #         )

        if self.status in (
            PersistenceStatus.COMMITTED,
            PersistenceStatus.COMMITTED_WITH_WARNINGS,
        ):
            if self.verification_state is VerificationState.FAILED:
                raise ValueError(
                    "Successful commit statuses cannot have failed verification."
                )

        if self.status is PersistenceStatus.REJECTED:
            if self.commit_state is not CommitState.NOT_COMMITTED:
                raise ValueError(
                    "REJECTED status requires NOT_COMMITTED commit_state."
                )

            if self.temp_path is not None:
                raise ValueError(
                    "REJECTED status cannot have a temp_path."
                )

            if self.cleanup_state is not CleanupState.NOT_NEEDED:
                raise ValueError(
                    "REJECTED status requires NOT_NEEDED cleanup."
                )

        if self.status is PersistenceStatus.REJECTED:
            if self.bytes_written != 0:
                raise ValueError(
                    "REJECTED status requires bytes_written to be 0."
                )

            if self.durability_state is not DurabilityState.NOT_REQUESTED:
                raise ValueError(
                    "REJECTED status requires NOT_REQUESTED durability."
                )

        if self.status is PersistenceStatus.COMMIT_UNKNOWN:
            if self.commit_state is not CommitState.OUTCOME_UNKNOWN:
                raise ValueError(
                    "COMMIT_UNKNOWN requires OUTCOME_UNKNOWN commit_state."
                )

            if self.cleanup_state not in (
                CleanupState.PRESERVED,
                CleanupState.NOT_NEEDED,
                CleanupState.FAILED,
            ):
                raise ValueError(
                    "COMMIT_UNKNOWN requires preserved, unnecessary, "
                    "or failed cleanup."
                )

        if self.status is PersistenceStatus.FAILED:
            if self.commit_state is not CommitState.NOT_COMMITTED:
                raise ValueError(
                    "FAILED status requires NOT_COMMITTED commit_state."
                )


class ArtifactValidator(Protocol):
    def __call__(self, artifact_path: Path) -> bool:
        ...


class SafePersistence:
    """
    Security-oriented persistence boundary.

    Coordinates validated filesystem paths, owned temporary-file
    creation, payload writing, synchronization, pre-commit checks,
    atomic commit, and temporary-file cleanup.

    Artifact validation, post-commit content verification, and
    directory durability handling are implemented. Full pipeline
    integration remains pending.
    """

    @staticmethod
    def _validate_inputs(
        *,
        destination: Path,
        payload: bytes,
        authorized_root: Path,
        collision_mode: CollisionMode,
        validator: ArtifactValidator | None,
        verification_required: bool,
    ) -> None:
        if not isinstance(destination, Path):
            raise TypeError("destination must be a Path.")

        if not isinstance(payload, bytes):
            raise TypeError("payload must be bytes.")

        if not isinstance(authorized_root, Path):
            raise TypeError("authorized_root must be a Path.")

        if not isinstance(collision_mode, CollisionMode):
            raise TypeError("collision_mode must be a CollisionMode.")

        if validator is not None and not callable(validator):
            raise TypeError("validator must be callable or None.")

        if type(verification_required) is not bool:
            raise TypeError("verification_required must be bool.")

    @staticmethod
    def _cleanup_temp(
        ownership,
        *,
        preserve_temp: bool = False,
    ) -> tuple[CleanupState, tuple[str, ...]]:
        try:
            result = cleanup_owned_temp_file(
                ownership,
                preserve_temp=preserve_temp,
            )
        except Exception as exc:
            return CleanupState.FAILED, (
                f"Cleanup raised an exception: {exc}",
            )

        if result.outcome is TempCleanupOutcome.CLEANED:
            return CleanupState.SUCCEEDED, ()

        if result.outcome is TempCleanupOutcome.NOT_NEEDED:
            return CleanupState.NOT_NEEDED, ()

        if result.outcome is TempCleanupOutcome.PRESERVED:
            return CleanupState.PRESERVED, ()

        return CleanupState.FAILED, (
            result.error or "Temp cleanup failed.",
        )

    @staticmethod
    def _verify_committed_artifact(
        destination: Path,
        expected_payload: bytes,
    ) -> bool:
        try:
            if not isinstance(destination, Path):
                return False

            if not destination.is_file():
                return False

            actual_payload = destination.read_bytes()

            return actual_payload == expected_payload

        except (OSError, RuntimeError, ValueError):
            return False

    @staticmethod
    def persist_bytes(
        *,
        destination: Path,
        payload: bytes,
        authorized_root: Path,
        collision_mode: CollisionMode,
        validator: ArtifactValidator | None = None,
        verification_required: bool = False,
    ) -> PersistenceResult:
        SafePersistence._validate_inputs(
            destination=destination,
            payload=payload,
            authorized_root=authorized_root,
            collision_mode=collision_mode,
            validator=validator,
            verification_required=verification_required,
        )

        try:
            validated_target = PathSafety.validate_write_target(
                destination,
                authorized_root,
            )
        except WriteTargetValidationError:
            return SafePersistence._persist_bytes_unlocked(
                destination=destination,
                payload=payload,
                authorized_root=authorized_root,
                collision_mode=collision_mode,
                validator=validator,
                verification_required=verification_required,
            )

        directory = validated_target.path.parent
        directory_lock = _exclusive_directory_transaction_lock(directory)
        try:
            directory_lock.__enter__()
        except OSError as exc:
            recovery_report = _failed_recovery_report(
                directory,
                error=f"Could not acquire recovery lock: {exc}",
            )
            return SafePersistence._recovery_failure_result(
                validated_target.path,
                verification_required,
                recovery_report,
            )

        try:
            recovery_report = _recover_transaction_journals_locked(
                directory
            )
            if not recovery_report.succeeded:
                return SafePersistence._recovery_failure_result(
                    validated_target.path,
                    verification_required,
                    recovery_report,
                )

            unresolved_destination = next(
                (
                    item
                    for item in recovery_report.transactions
                    if (
                        item.destination == validated_target.path
                        and item.recovered_state
                        is TransactionJournalState.OUTCOME_UNKNOWN
                    )
                ),
                None,
            )
            if unresolved_destination is not None:
                return SafePersistence._recovery_failure_result(
                    validated_target.path,
                    verification_required,
                    recovery_report,
                    reason=(
                        "An OUTCOME_UNKNOWN transaction already exists "
                        "for this destination; refusing automatic retry."
                    ),
                )

            result = SafePersistence._persist_bytes_unlocked(
                destination=destination,
                payload=payload,
                authorized_root=authorized_root,
                collision_mode=collision_mode,
                validator=validator,
                verification_required=verification_required,
            )
            return dataclass_replace(
                result,
                recovery_report=recovery_report,
            )
        finally:
            directory_lock.__exit__(None, None, None)

    @staticmethod
    def _recovery_failure_result(
        destination: Path,
        verification_required: bool,
        recovery_report: PersistenceRecoveryReport,
        *,
        reason: str | None = None,
    ) -> PersistenceResult:
        return PersistenceResult(
            status=PersistenceStatus.FAILED,
            destination=destination,
            temp_path=None,
            commit_state=CommitState.NOT_COMMITTED,
            verification_state=(
                VerificationState.NOT_RUN
                if verification_required
                else VerificationState.NOT_REQUIRED
            ),
            cleanup_state=CleanupState.NOT_NEEDED,
            durability_state=DurabilityState.FAILED,
            bytes_written=0,
            verified=False,
            primary_error=(
                reason
                or "Startup recovery failed closed: "
                f"{recovery_report.error}"
            ),
            secondary_errors=tuple(
                str(path) for path in recovery_report.unresolved
            ),
            recovery_report=recovery_report,
        )

    @staticmethod
    def _persist_bytes_unlocked(
        *,
        destination: Path,
        payload: bytes,
        authorized_root: Path,
        collision_mode: CollisionMode,
        validator: ArtifactValidator | None = None,
        verification_required: bool = False,
    ) -> PersistenceResult:
        SafePersistence._validate_inputs(
            destination=destination,
            payload=payload,
            authorized_root=authorized_root,
            collision_mode=collision_mode,
            validator=validator,
            verification_required=verification_required,
        )

        try:
            validated_target = PathSafety.validate_write_target(
                destination,
                authorized_root,
            )
        except WriteTargetValidationError as exc:
            return PersistenceResult(
                status=PersistenceStatus.REJECTED,
                destination=destination,
                temp_path=None,
                commit_state=CommitState.NOT_COMMITTED,
                verification_state=(
                    VerificationState.NOT_RUN
                    if verification_required
                    else VerificationState.NOT_REQUIRED
                ),
                cleanup_state=CleanupState.NOT_NEEDED,
                durability_state=DurabilityState.NOT_REQUESTED,
                bytes_written=0,
                verified=False,
                primary_error=str(exc),
                secondary_errors=(),
            )
        # No filesystem write operation is implemented here.
        ownership = None
        bytes_written = 0

        try:
            ownership = create_owned_temp_file(validated_target.path)

            bytes_written = write_owned_temp_bytes(
                ownership,
                payload,
            )

        except Exception as exc:
            cleanup_state = CleanupState.NOT_NEEDED
            secondary_errors = ()

            if ownership is not None:
                cleanup_state, secondary_errors = (
                    SafePersistence._cleanup_temp(
                        ownership,
                    )
                )

            return PersistenceResult(
                status=PersistenceStatus.FAILED,
                destination=validated_target.path,
                temp_path=(
                    ownership.path
                    if ownership is not None
                    else None
                ),
                commit_state=CommitState.NOT_COMMITTED,
                verification_state=(
                    VerificationState.NOT_RUN
                    if verification_required
                    else VerificationState.NOT_REQUIRED
                ),
                cleanup_state=cleanup_state,
                durability_state=DurabilityState.NOT_REQUESTED,
                bytes_written=(
                    exc.bytes_written
                    if isinstance(exc, TempWriteError)
                    else bytes_written
                ),
                verified=False,
                primary_error=str(exc),
                secondary_errors=secondary_errors,
            )

        if validator is not None:
            try:
                validation_passed = validator(ownership.path)

                if type(validation_passed) is not bool:
                    raise TypeError(
                        "Artifact validator must return bool."
                    )

                if not validation_passed:
                    raise ValueError(
                        "Artifact validation failed."
                    )

            except Exception as exc:
                cleanup_state, secondary_errors = (
                    SafePersistence._cleanup_temp(ownership)
                )

                return PersistenceResult(
                    status=PersistenceStatus.VERIFY_FAILED,
                    destination=validated_target.path,
                    temp_path=ownership.path,
                    commit_state=CommitState.NOT_COMMITTED,
                    verification_state=VerificationState.FAILED,
                    cleanup_state=cleanup_state,
                    durability_state=DurabilityState.NOT_REQUESTED,
                    bytes_written=bytes_written,
                    verified=False,
                    primary_error=str(exc),
                    secondary_errors=secondary_errors,
                )
        sync_completed = False
        durability_state = DurabilityState.NOT_REQUESTED

        try:
            sync_owned_temp_file(ownership)
            sync_completed = True
            durability_state = DurabilityState.DATA_SYNCED

        except TempSyncError as exc:
            cleanup_state, secondary_errors = (
                SafePersistence._cleanup_temp(ownership)
            )

            return PersistenceResult(
                status=PersistenceStatus.FAILED,
                destination=validated_target.path,
                temp_path=ownership.path,
                commit_state=CommitState.NOT_COMMITTED,
                verification_state=(
                    VerificationState.NOT_RUN
                    if verification_required
                    else VerificationState.NOT_REQUIRED
                ),
                cleanup_state=cleanup_state,
                durability_state=DurabilityState.FAILED,
                bytes_written=bytes_written,
                verified=False,
                primary_error=str(exc),
                secondary_errors=secondary_errors,
            )

        gate = evaluate_pre_commit_gate(
            ownership=ownership,
            expected_bytes=len(payload),
            bytes_written=bytes_written,
            sync_completed=sync_completed,
        )

        if not gate.allowed:
            cleanup_state, secondary_errors = (
                SafePersistence._cleanup_temp(ownership)
            )

            return PersistenceResult(
                status=PersistenceStatus.FAILED,
                destination=validated_target.path,
                temp_path=ownership.path,
                commit_state=CommitState.NOT_COMMITTED,
                verification_state=(
                    VerificationState.NOT_RUN
                    if verification_required
                    else VerificationState.NOT_REQUIRED
                ),
                cleanup_state=cleanup_state,
                durability_state=durability_state,
                bytes_written=bytes_written,
                verified=False,
                primary_error=f"Pre-commit gate denied: {gate.reason}",
                secondary_errors=secondary_errors,
            )

        commit_mode = (
            AtomicCommitMode.FAIL_IF_EXISTS
            if collision_mode is CollisionMode.FAIL_IF_EXISTS
            else AtomicCommitMode.REPLACE
        )

        journal_record = TransactionJournalRecord(
            transaction_id=ownership.transaction_id,
            destination=validated_target.path,
            expected_sha256=hashlib.sha256(payload).hexdigest(),
            collision_mode=collision_mode,
            state=TransactionJournalState.PREPARED,
            temp_path=ownership.path,
            temp_identity=ownership.identity,
        )
        journal_warnings: list[str] = []

        try:
            journal_warnings.extend(
                _write_transaction_journal(journal_record)
            )
            committing_record = journal_record.transition(
                TransactionJournalState.COMMITTING
            )
            journal_warnings.extend(
                _write_transaction_journal(committing_record)
            )
            journal_record = committing_record
        except TransactionJournalError as exc:
            try:
                not_committed_record = journal_record.transition(
                    TransactionJournalState.NOT_COMMITTED
                )
                journal_warnings.extend(
                    _write_transaction_journal(not_committed_record)
                )
            except TransactionJournalError as journal_exc:
                journal_warnings.append(
                    f"Could not persist NOT_COMMITTED journal state: "
                    f"{journal_exc}"
                )

            cleanup_state, cleanup_errors = (
                SafePersistence._cleanup_temp(ownership)
            )
            return PersistenceResult(
                status=PersistenceStatus.FAILED,
                destination=validated_target.path,
                temp_path=ownership.path,
                commit_state=CommitState.NOT_COMMITTED,
                verification_state=(
                    VerificationState.NOT_RUN
                    if verification_required
                    else VerificationState.NOT_REQUIRED
                ),
                cleanup_state=cleanup_state,
                durability_state=(
                    DurabilityState.PARTIAL
                    if journal_warnings
                    else DurabilityState.FAILED
                ),
                bytes_written=bytes_written,
                verified=False,
                primary_error=str(exc),
                secondary_errors=(
                    *journal_warnings,
                    *cleanup_errors,
                ),
            )

        commit_result = commit_owned_temp_file(
            ownership=ownership,
            destination=validated_target.path,
            mode=commit_mode,
            gate=gate,
        )

        terminal_journal_state = {
            AtomicCommitOutcome.COMMITTED: (
                TransactionJournalState.COMMITTED
            ),
            AtomicCommitOutcome.NOT_COMMITTED: (
                TransactionJournalState.NOT_COMMITTED
            ),
            AtomicCommitOutcome.OUTCOME_UNKNOWN: (
                TransactionJournalState.OUTCOME_UNKNOWN
            ),
        }[commit_result.outcome]

        try:
            terminal_record = journal_record.transition(
                terminal_journal_state
            )
            journal_warnings.extend(
                _write_transaction_journal(terminal_record)
            )
        except TransactionJournalError as exc:
            journal_warnings.append(
                f"Failed to persist terminal transaction journal state: "
                f"{exc}"
            )

        verification_state = (
            VerificationState.NOT_RUN
            if verification_required
            else VerificationState.NOT_REQUIRED
        )
        verified = False
        verification_error = None

        if commit_result.outcome is AtomicCommitOutcome.COMMITTED:
            commit_state = CommitState.COMMITTED

            directory_sync_errors = ()

            directory_sync_result = sync_committed_directory(
                validated_target.path,
            )

            if directory_sync_result.state is DirectorySyncState.SYNCED:
                durability_state = DurabilityState.DIRECTORY_SYNCED

            else:
                durability_state = DurabilityState.PARTIAL

                directory_sync_errors = (
                    directory_sync_result.error
                    or "Directory sync is unsupported.",
                )

            if verification_required:
                verified = SafePersistence._verify_committed_artifact(
                    validated_target.path,
                    payload,
                )

                verification_state = (
                    VerificationState.PASSED
                    if verified
                    else VerificationState.FAILED
                )

                if not verified:
                    verification_error = (
                        "Committed artifact verification failed."
                    )

            cleanup_state, cleanup_errors = (
                SafePersistence._cleanup_temp(ownership)
            )

            secondary_errors = (
                *directory_sync_errors,
                *journal_warnings,
                *cleanup_errors,
            )

        elif commit_result.outcome is AtomicCommitOutcome.NOT_COMMITTED:
            commit_state = CommitState.NOT_COMMITTED

            cleanup_state, secondary_errors = (
                SafePersistence._cleanup_temp(ownership)
            )
            secondary_errors = (
                *journal_warnings,
                *secondary_errors,
            )

        else:
            commit_state = CommitState.OUTCOME_UNKNOWN

            cleanup_state, secondary_errors = (
                SafePersistence._cleanup_temp(
                    ownership,
                    preserve_temp=True,
                )
            )
            secondary_errors = (
                *journal_warnings,
                *secondary_errors,
            )

        if journal_warnings and durability_state in (
            DurabilityState.DATA_SYNCED,
            DurabilityState.DIRECTORY_SYNCED,
        ):
            durability_state = DurabilityState.PARTIAL

        if verification_state is VerificationState.FAILED:
            status = PersistenceStatus.VERIFY_FAILED

        elif commit_state is CommitState.COMMITTED:
            status = (
                PersistenceStatus.COMMITTED
                if (
                    cleanup_state is not CleanupState.FAILED
                    and not secondary_errors
                )
                else PersistenceStatus.COMMITTED_WITH_WARNINGS
            )

        elif commit_state is CommitState.OUTCOME_UNKNOWN:
            status = PersistenceStatus.COMMIT_UNKNOWN

        else:
            status = PersistenceStatus.FAILED

        return PersistenceResult(
            status=status,
            destination=validated_target.path,
            temp_path=ownership.path,
            commit_state=commit_state,
            verification_state=verification_state,
            verified=verified,
            cleanup_state=cleanup_state,
            durability_state=durability_state,
            bytes_written=bytes_written,
            primary_error=(
                verification_error
                if verification_error is not None
                else commit_result.error
            ),
            secondary_errors=secondary_errors,
        )
