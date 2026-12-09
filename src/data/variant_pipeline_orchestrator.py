from __future__ import annotations

import hashlib
import json
import os
import re
import stat
import uuid
from dataclasses import dataclass, field, replace
from enum import Enum
from pathlib import Path
from typing import Any

from src.safety.safe_persistence import (
    CollisionMode,
    PersistenceRecoveryReport,
    PersistenceStatus,
    SafePersistence,
    recover_transaction_journals,
)
from src.data.variant_registry import (
    VARIANT_REGISTRY_COLUMNS,
    VariantRegistryHashError,
    VariantRegistry,
    VariantRegistryRecord,
)
from src.transformations.variant_generator import (
    GeneratedVariant,
    VariantGenerationResult,
)


class VariantPersistenceStage(str, Enum):
    WRITE = "write"
    HASH_VERIFICATION = "hash_verification"
    REGISTRY = "registry"
    JOURNAL = "journal"
    RECONCILIATION = "reconciliation"


class VariantPersistenceState(str, Enum):
    PENDING = "PENDING"
    WRITTEN = "WRITTEN"
    REGISTERED = "REGISTERED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"


_VARIANT_JOURNAL_PREFIX = ".variant-transaction-"
_VARIANT_ARTIFACT_PATTERN = re.compile(r".+_v\d{3}\.txt$")
_VARIANT_REGISTRY_COLUMNS = tuple(VARIANT_REGISTRY_COLUMNS)


@dataclass(frozen=True)
class _VariantJournalEntry:
    transaction_id: str
    state: VariantPersistenceState
    artifact_path: Path
    expected_sha256: str
    registry_record: VariantRegistryRecord
    artifact_identity: tuple[int, int] | None = None

    @property
    def journal_path(self) -> Path:
        return self.artifact_path.parent / (
            f"{_VARIANT_JOURNAL_PREFIX}{self.transaction_id}.json"
        )

    def to_json_bytes(self) -> bytes:
        return json.dumps(
            {
                "schema_version": 1,
                "transaction_id": self.transaction_id,
                "state": self.state.value,
                "artifact_path": str(self.artifact_path),
                "expected_sha256": self.expected_sha256,
                "artifact_identity": (
                    list(self.artifact_identity)
                    if self.artifact_identity is not None
                    else None
                ),
                "registry_record": {
                    name: getattr(self.registry_record, name)
                    for name in _VARIANT_REGISTRY_COLUMNS
                },
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")

    @classmethod
    def from_json_bytes(cls, payload: bytes) -> _VariantJournalEntry:
        data = json.loads(payload.decode("utf-8"))
        expected_keys = {
            "schema_version",
            "transaction_id",
            "state",
            "artifact_path",
            "expected_sha256",
            "artifact_identity",
            "registry_record",
        }
        if not isinstance(data, dict) or set(data) != expected_keys:
            raise ValueError("Variant journal has an invalid schema.")
        if data["schema_version"] != 1:
            raise ValueError("Unsupported variant journal schema.")

        transaction_id = data["transaction_id"]
        if (
            not isinstance(transaction_id, str)
            or len(transaction_id) != 32
            or any(
                character not in "0123456789abcdef"
                for character in transaction_id
            )
        ):
            raise ValueError("Variant journal transaction ID is invalid.")

        artifact_path = Path(data["artifact_path"])
        if not artifact_path.is_absolute():
            raise ValueError("Variant journal artifact path is not absolute.")

        expected_sha256 = data["expected_sha256"]
        if (
            not isinstance(expected_sha256, str)
            or len(expected_sha256) != 64
            or any(
                character not in "0123456789abcdef"
                for character in expected_sha256
            )
        ):
            raise ValueError("Variant journal SHA-256 is invalid.")

        identity_value = data["artifact_identity"]
        identity = None
        if identity_value is not None:
            if (
                not isinstance(identity_value, list)
                or len(identity_value) != 2
                or any(
                    isinstance(value, bool)
                    or not isinstance(value, int)
                    or value < 0
                    for value in identity_value
                )
            ):
                raise ValueError("Variant journal file identity is invalid.")
            identity = (identity_value[0], identity_value[1])

        record_data = data["registry_record"]
        if (
            not isinstance(record_data, dict)
            or set(record_data) != set(_VARIANT_REGISTRY_COLUMNS)
        ):
            raise ValueError("Variant journal registry record is invalid.")
        record = VariantRegistryRecord(**record_data)
        if (
            record.source_path != str(artifact_path)
            or record.source_hash != expected_sha256
        ):
            raise ValueError(
                "Variant journal record does not match artifact metadata."
            )
        VariantRegistry._validate_record(record)
        state = VariantPersistenceState(data["state"])
        if (
            state in (
                VariantPersistenceState.WRITTEN,
                VariantPersistenceState.REGISTERED,
            )
            and identity is None
        ):
            raise ValueError(
                f"{state.value} journal has no verified artifact identity."
            )
        if state is VariantPersistenceState.PENDING and identity is not None:
            raise ValueError("PENDING journal has an unexpected file identity.")

        return cls(
            transaction_id=transaction_id,
            state=state,
            artifact_path=artifact_path,
            expected_sha256=expected_sha256,
            registry_record=record,
            artifact_identity=identity,
        )


@dataclass(frozen=True)
class VariantReconciliationDiagnostic:
    transaction_id: str | None
    variant_id: str | None
    state: VariantPersistenceState
    artifact_path: str | None
    outcome: str
    message: str | None = None
    artifact_identity: tuple[int, int] | None = None
    sha256: str | None = None


@dataclass(frozen=True)
class VariantReconciliationReport:
    root: Path | None
    diagnostics: tuple[VariantReconciliationDiagnostic, ...] = ()
    orphan_artifacts: tuple[Path, ...] = ()
    unresolved: tuple[Path, ...] = ()
    persistence_reports: tuple[PersistenceRecoveryReport, ...] = ()
    errors: tuple[str, ...] = ()

    @property
    def succeeded(self) -> bool:
        return not self.errors


class VariantReconciliationError(RuntimeError):
    """Raised when reconciliation cannot safely precede variant writes."""


@dataclass(frozen=True)
class VariantPersistenceError:
    error_type: str
    stage: VariantPersistenceStage
    transaction_id: str
    artifact_path: str | None
    message: str
    original_exception: Exception = field(repr=False, compare=False)
    cause: BaseException | None = field(
        default=None,
        repr=False,
        compare=False,
    )


@dataclass(frozen=True)
class VariantPersistenceResult:
    variant_id: str
    written: bool
    registered: bool
    source_path: str | None = None
    error: str | None = None
    transaction_id: str | None = None
    error_details: VariantPersistenceError | None = None
    state: VariantPersistenceState | None = None

    def __post_init__(self) -> None:
        if self.state is not None:
            return
        if self.registered and self.written:
            state = VariantPersistenceState.REGISTERED
        elif self.written:
            state = VariantPersistenceState.WRITTEN
        elif self.error:
            state = VariantPersistenceState.FAILED
        else:
            state = VariantPersistenceState.PENDING
        object.__setattr__(self, "state", state)

    @property
    def success(self) -> bool:
        return (
            self.written
            and self.registered
            and self.state is VariantPersistenceState.REGISTERED
        )

@dataclass
class VariantPipelineSampleResult:
    generation_result: VariantGenerationResult
    persistence_results: list[VariantPersistenceResult] = field(
        default_factory=list
    )
    reconciliation_report: VariantReconciliationReport | None = None

    @property
    def written_count(self) -> int:
        return sum(item.written for item in self.persistence_results)

    @property
    def registered_count(self) -> int:
        return sum(item.registered for item in self.persistence_results)

    @property
    def failed_count(self) -> int:
        return sum(not item.success for item in self.persistence_results)


def _variant_payload(variant: GeneratedVariant) -> bytes:
    normalized_text = variant.transformed_text.replace(
        "\r\n", "\n"
    ).replace("\r", "\n")
    return normalized_text.encode("utf-8")


def _file_identity_and_sha256(
    path: Path,
    expected_identity: tuple[int, int] | None = None,
) -> tuple[tuple[int, int], str]:
    path_stat = os.lstat(path)
    if not stat.S_ISREG(path_stat.st_mode):
        raise OSError("Artifact is not a regular file.")
    no_follow = getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, os.O_RDONLY | no_follow)
    try:
        opened_stat = os.fstat(descriptor)
        if not stat.S_ISREG(opened_stat.st_mode):
            raise OSError("Artifact is not a regular file.")
        identity = (opened_stat.st_dev, opened_stat.st_ino)
        if identity != (path_stat.st_dev, path_stat.st_ino):
            raise OSError("Artifact path changed before it was opened.")
        if expected_identity is not None and identity != expected_identity:
            raise OSError("Artifact file identity does not match journal.")

        digest = hashlib.sha256()
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)

        current_stat = os.lstat(path)
        if (
            not stat.S_ISREG(current_stat.st_mode)
            or (current_stat.st_dev, current_stat.st_ino) != identity
        ):
            raise OSError("Artifact path identity changed during verification.")
        return identity, digest.hexdigest()
    finally:
        os.close(descriptor)


def _read_regular_file(path: Path) -> bytes:
    path_stat = os.lstat(path)
    if not stat.S_ISREG(path_stat.st_mode):
        raise ValueError("Variant journal is not a regular file.")
    no_follow = getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, os.O_RDONLY | no_follow)
    try:
        opened_stat = os.fstat(descriptor)
        if not stat.S_ISREG(opened_stat.st_mode):
            raise ValueError("Variant journal is not a regular file.")
        if (
            (opened_stat.st_dev, opened_stat.st_ino)
            != (path_stat.st_dev, path_stat.st_ino)
        ):
            raise ValueError("Variant journal changed before it was opened.")
        if opened_stat.st_size > 1024 * 1024:
            raise ValueError("Variant journal exceeds the supported size.")
        chunks = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        current_stat = os.lstat(path)
        if (
            not stat.S_ISREG(current_stat.st_mode)
            or (current_stat.st_dev, current_stat.st_ino)
            != (opened_stat.st_dev, opened_stat.st_ino)
        ):
            raise ValueError("Variant journal identity changed while reading.")
        return b"".join(chunks)
    finally:
        os.close(descriptor)


def _persist_variant_journal(
    entry: _VariantJournalEntry,
    *,
    collision_mode: CollisionMode,
) -> None:
    directory = entry.journal_path.parent
    directory.mkdir(parents=True, exist_ok=True)
    result = SafePersistence.persist_bytes(
        destination=entry.journal_path,
        payload=entry.to_json_bytes(),
        authorized_root=directory.resolve(),
        collision_mode=collision_mode,
    )
    if result.status not in (
        PersistenceStatus.COMMITTED,
        PersistenceStatus.COMMITTED_WITH_WARNINGS,
    ):
        raise OSError(
            result.primary_error
            or (
                "Variant transaction journal persistence failed: "
                f"{result.status.value}"
            )
        )


def _read_variant_journal(path: Path) -> _VariantJournalEntry:
    entry = _VariantJournalEntry.from_json_bytes(
        _read_regular_file(path)
    )
    if entry.journal_path != path:
        raise ValueError("Variant journal path does not match its ID.")
    return entry


class VariantPipelineOrchestrator:
    """Orchestrate generation, writing, and registry persistence."""

    def __init__(
        self,
        generator: Any,
        writer: Any,
        registry: Any,
        report: Any,
        validator_version: str,
    ) -> None:
        if not validator_version:
            raise ValueError("validator_version must be non-empty.")

        self.generator = generator
        self.writer = writer
        self.registry = registry
        self.report = report
        self.validator_version = validator_version

    def _artifact_root(self) -> Path | None:
        root = getattr(self.writer, "variants_root", None)
        if not isinstance(root, (str, Path)):
            return None
        return Path(root).resolve()

    @staticmethod
    def _registry_record_values(
        record: VariantRegistryRecord,
    ) -> dict[str, str]:
        return {
            column: str(getattr(record, column))
            for column in _VARIANT_REGISTRY_COLUMNS
        }

    def _registry_rows(self) -> list[dict[str, str]]:
        rows = self.registry.read_all()
        if not isinstance(rows, list) or any(
            not isinstance(row, dict) for row in rows
        ):
            raise TypeError("Variant registry returned invalid records.")
        return rows

    def _registry_record_status(
        self,
        record: VariantRegistryRecord,
    ) -> tuple[str, list[dict[str, str]]]:
        rows = self._registry_rows()
        matching_id = [
            row for row in rows
            if row.get("variant_id") == record.variant_id
        ]
        if not matching_id:
            return "missing", rows
        if (
            len(matching_id) == 1
            and matching_id[0] == self._registry_record_values(record)
        ):
            return "exact", rows
        return "conflict", rows

    @staticmethod
    def _verify_journaled_artifact(
        entry: _VariantJournalEntry,
        root: Path,
    ) -> tuple[bool, str | None]:
        try:
            resolved_path = entry.artifact_path.resolve(strict=True)
            if (
                resolved_path != entry.artifact_path
                or not resolved_path.is_relative_to(root)
            ):
                return False, "Artifact path does not match its journal."
            if entry.artifact_identity is None:
                return False, "Journal has no verified artifact identity."
            identity, digest = _file_identity_and_sha256(
                resolved_path,
                entry.artifact_identity,
            )
            if identity != entry.artifact_identity:
                return False, "Artifact identity changed."
            if digest != entry.expected_sha256:
                return False, "Artifact SHA-256 does not match journal."
        except (OSError, RuntimeError, ValueError) as exc:
            return False, str(exc)
        return True, None

    @staticmethod
    def _save_entry_state(
        entry: _VariantJournalEntry,
        state: VariantPersistenceState,
    ) -> _VariantJournalEntry:
        updated = replace(entry, state=state)
        _persist_variant_journal(
            updated,
            collision_mode=CollisionMode.REPLACE,
        )
        return updated

    def _reconcile_entry(
        self,
        entry: _VariantJournalEntry,
        root: Path,
    ) -> tuple[
        _VariantJournalEntry,
        VariantReconciliationDiagnostic,
        bool,
        str | None,
    ]:
        current = entry
        path_text = str(entry.artifact_path)

        def finish(
            outcome: str,
            *,
            unresolved: bool = False,
            message: str | None = None,
        ):
            return (
                current,
                VariantReconciliationDiagnostic(
                    transaction_id=current.transaction_id,
                    variant_id=current.registry_record.variant_id,
                    state=current.state,
                    artifact_path=path_text,
                    outcome=outcome,
                    message=message,
                ),
                unresolved,
                (
                    message
                    if outcome in ("error", "registration_pending")
                    else None
                ),
            )

        if entry.state is VariantPersistenceState.PENDING:
            try:
                current = self._save_entry_state(
                    entry,
                    VariantPersistenceState.UNKNOWN,
                )
            except Exception as exc:
                return finish("error", unresolved=True, message=str(exc))
            return finish(
                "pending_without_commit_evidence",
                unresolved=True,
                message="PENDING has no verified artifact identity.",
            )

        if entry.state is VariantPersistenceState.FAILED:
            try:
                entry.artifact_path.lstat()
            except FileNotFoundError:
                return finish("failed_retained")
            except OSError as exc:
                return finish("error", unresolved=True, message=str(exc))
            try:
                current = self._save_entry_state(
                    entry,
                    VariantPersistenceState.UNKNOWN,
                )
            except Exception as exc:
                return finish("error", unresolved=True, message=str(exc))
            return finish(
                "failed_artifact_present",
                unresolved=True,
                message="FAILED transaction has an artifact; preserved.",
            )

        verified, reason = self._verify_journaled_artifact(entry, root)
        if not verified:
            if entry.state is not VariantPersistenceState.UNKNOWN:
                try:
                    current = self._save_entry_state(
                        entry,
                        VariantPersistenceState.UNKNOWN,
                    )
                except Exception as exc:
                    return finish("error", unresolved=True, message=str(exc))
            return finish(
                "artifact_unverified",
                unresolved=True,
                message=reason,
            )

        try:
            registry_status, _ = self._registry_record_status(
                entry.registry_record
            )
        except Exception as exc:
            if entry.state is not VariantPersistenceState.UNKNOWN:
                try:
                    current = self._save_entry_state(
                        entry,
                        VariantPersistenceState.UNKNOWN,
                    )
                except Exception as journal_exc:
                    return finish(
                        "error",
                        unresolved=True,
                        message=f"{exc}; journal update failed: {journal_exc}",
                    )
            return finish("error", unresolved=True, message=str(exc))

        if registry_status == "exact":
            verified, reason = self._verify_journaled_artifact(
                entry,
                root,
            )
            if not verified:
                try:
                    current = self._save_entry_state(
                        entry,
                        VariantPersistenceState.UNKNOWN,
                    )
                except Exception as exc:
                    return finish("error", unresolved=True, message=str(exc))
                return finish(
                    "artifact_unverified",
                    unresolved=True,
                    message=reason,
                )
            if entry.state is not VariantPersistenceState.REGISTERED:
                try:
                    current = self._save_entry_state(
                        entry,
                        VariantPersistenceState.REGISTERED,
                    )
                except Exception as exc:
                    return finish("error", unresolved=True, message=str(exc))
            return finish("registered_verified")

        if registry_status == "conflict":
            if entry.state is not VariantPersistenceState.UNKNOWN:
                try:
                    current = self._save_entry_state(
                        entry,
                        VariantPersistenceState.UNKNOWN,
                    )
                except Exception as exc:
                    return finish("error", unresolved=True, message=str(exc))
            return finish(
                "registry_conflict",
                unresolved=True,
                message="Registry contains a non-matching variant ID.",
            )

        if entry.state is VariantPersistenceState.REGISTERED:
            try:
                current = self._save_entry_state(
                    entry,
                    VariantPersistenceState.UNKNOWN,
                )
            except Exception as exc:
                return finish("error", unresolved=True, message=str(exc))
            return finish(
                "registered_row_missing",
                unresolved=True,
                message="Registered journal has no matching registry row.",
            )

        if entry.state is VariantPersistenceState.UNKNOWN:
            return finish(
                "unknown_preserved",
                unresolved=True,
                message="UNKNOWN transactions are not automatically retried.",
            )

        try:
            self.registry.register(entry.registry_record)
            verified, reason = self._verify_journaled_artifact(
                entry,
                root,
            )
            if not verified:
                raise VariantRegistryHashError(
                    reason or "Artifact changed during registry registration."
                )
            registry_status, _ = self._registry_record_status(
                entry.registry_record
            )
            if registry_status != "exact":
                raise RuntimeError(
                    "Registry returned without a matching persisted row."
                )
            current = self._save_entry_state(
                entry,
                VariantPersistenceState.REGISTERED,
            )
            return finish("registered_after_verification")
        except Exception as exc:
            verified, reason = self._verify_journaled_artifact(
                entry,
                root,
            )
            if not verified:
                try:
                    current = self._save_entry_state(
                        entry,
                        VariantPersistenceState.UNKNOWN,
                    )
                except Exception as journal_exc:
                    return finish(
                        "error",
                        unresolved=True,
                        message=f"{reason}; journal update failed: {journal_exc}",
                    )
                return finish(
                    "artifact_unverified",
                    unresolved=True,
                    message=f"{exc}; {reason}",
                )
            try:
                registry_status, _ = self._registry_record_status(
                    entry.registry_record
                )
            except Exception as read_exc:
                try:
                    current = self._save_entry_state(
                        entry,
                        VariantPersistenceState.UNKNOWN,
                    )
                except Exception as journal_exc:
                    return finish(
                        "error",
                        unresolved=True,
                        message=(
                            f"{exc}; registry read failed: {read_exc}; "
                            f"journal update failed: {journal_exc}"
                        ),
                    )
                return finish(
                    "error",
                    unresolved=True,
                    message=f"{exc}; registry read failed: {read_exc}",
                )

            if registry_status == "exact":
                try:
                    current = self._save_entry_state(
                        entry,
                        VariantPersistenceState.REGISTERED,
                    )
                except Exception as journal_exc:
                    return finish(
                        "error",
                        unresolved=True,
                        message=(
                            f"Registry row verified but journal update failed: "
                            f"{journal_exc}"
                        ),
                    )
                return finish(
                    "registered_after_interrupted_write",
                    message=str(exc),
                )
            if registry_status == "conflict":
                try:
                    current = self._save_entry_state(
                        entry,
                        VariantPersistenceState.UNKNOWN,
                    )
                except Exception as journal_exc:
                    return finish(
                        "error",
                        unresolved=True,
                        message=f"{exc}; journal update failed: {journal_exc}",
                    )
                return finish(
                    "registry_conflict",
                    unresolved=True,
                    message=str(exc),
                )
            return finish(
                "registration_pending",
                unresolved=True,
                message=str(exc),
            )

    def reconcile(self) -> VariantReconciliationReport:
        """Recover and reconcile variant journals without deleting artifacts."""
        root = self._artifact_root()
        if root is None or not root.exists():
            return VariantReconciliationReport(root=root)
        if not root.is_dir():
            return VariantReconciliationReport(
                root=root,
                errors=("Variant output root is not a directory.",),
            )

        journal_paths = sorted(
            root.rglob(f"{_VARIANT_JOURNAL_PREFIX}*.json")
        )
        persistence_reports = []
        failed_recovery_directories: set[Path] = set()
        errors: list[str] = []
        unresolved: list[Path] = []
        diagnostics: list[VariantReconciliationDiagnostic] = []
        entries: list[_VariantJournalEntry] = []

        for directory in sorted({path.parent for path in journal_paths}):
            recovery_report = recover_transaction_journals(directory)
            persistence_reports.append(recovery_report)
            if not recovery_report.succeeded:
                failed_recovery_directories.add(directory)
                errors.append(
                    f"{directory}: {recovery_report.error}"
                )

        for journal_path in journal_paths:
            try:
                entry = _read_variant_journal(journal_path)
                canonical_artifact = entry.artifact_path.resolve(
                    strict=False
                )
                if (
                    canonical_artifact != entry.artifact_path
                    or not canonical_artifact.is_relative_to(root)
                ):
                    raise ValueError(
                        "Variant journal artifact path is not canonical "
                        "or escapes output root."
                    )
                entries.append(entry)
            except Exception as exc:
                errors.append(f"{journal_path}: {exc}")
                unresolved.append(journal_path)
                diagnostics.append(
                    VariantReconciliationDiagnostic(
                        transaction_id=None,
                        variant_id=None,
                        state=VariantPersistenceState.UNKNOWN,
                        artifact_path=None,
                        outcome="corrupt_journal",
                        message=str(exc),
                    )
                )

        referenced_paths = {entry.artifact_path for entry in entries}
        if not errors:
            try:
                self._registry_rows()
            except Exception as exc:
                errors.append(
                    f"Could not read registry before reconciliation: {exc}"
                )
        if errors:
            for entry in entries:
                unresolved.append(entry.artifact_path)
                diagnostics.append(
                    VariantReconciliationDiagnostic(
                        transaction_id=entry.transaction_id,
                        variant_id=entry.registry_record.variant_id,
                        state=entry.state,
                        artifact_path=str(entry.artifact_path),
                        outcome="reconciliation_blocked",
                    )
                )
            return VariantReconciliationReport(
                root=root,
                diagnostics=tuple(diagnostics),
                unresolved=tuple(dict.fromkeys(unresolved)),
                persistence_reports=tuple(persistence_reports),
                errors=tuple(errors),
            )

        for entry in entries:
            if entry.journal_path.parent in failed_recovery_directories:
                unresolved.append(entry.artifact_path)
                diagnostics.append(
                    VariantReconciliationDiagnostic(
                        transaction_id=entry.transaction_id,
                        variant_id=entry.registry_record.variant_id,
                        state=entry.state,
                        artifact_path=str(entry.artifact_path),
                        outcome="persistence_recovery_failed",
                    )
                )
                continue
            updated, diagnostic, is_unresolved, error = (
                self._reconcile_entry(entry, root)
            )
            diagnostics.append(diagnostic)
            if is_unresolved:
                unresolved.append(updated.artifact_path)
            if error is not None:
                errors.append(
                    f"{updated.transaction_id}: {error}"
                )

        orphan_artifacts: list[Path] = []
        try:
            registry_rows = self._registry_rows()
        except Exception as exc:
            registry_rows = []
            errors.append(f"Could not read registry during reconciliation: {exc}")

        for artifact_path in root.rglob("*_v[0-9][0-9][0-9].txt"):
            if (
                not _VARIANT_ARTIFACT_PATTERN.fullmatch(
                    artifact_path.name
                )
                or artifact_path in referenced_paths
            ):
                continue
            resolved_path = artifact_path
            identity = None
            digest = None
            try:
                resolved_path = artifact_path.resolve(strict=True)
                if (
                    resolved_path != artifact_path
                    or not resolved_path.is_relative_to(root)
                ):
                    raise ValueError(
                        "Orphan artifact path is a symlink or escapes root."
                    )
                identity, digest = _file_identity_and_sha256(artifact_path)
                matching_rows = [
                    row
                    for row in registry_rows
                    if (
                        row.get("variant_id") == artifact_path.stem
                        and row.get("source_path") == str(resolved_path)
                        and row.get("source_hash") == digest
                    )
                ]
                if len(matching_rows) == 1:
                    continue
                message = (
                    "Artifact has no transaction journal and cannot be "
                    "safely registered."
                )
            except (OSError, RuntimeError, ValueError) as exc:
                message = str(exc)

            orphan_artifacts.append(resolved_path)
            unresolved.append(orphan_artifacts[-1])
            diagnostics.append(
                VariantReconciliationDiagnostic(
                    transaction_id=None,
                    variant_id=artifact_path.stem,
                    state=VariantPersistenceState.UNKNOWN,
                    artifact_path=str(orphan_artifacts[-1]),
                    outcome="unowned_artifact",
                    message=message,
                    artifact_identity=identity,
                    sha256=digest,
                )
            )

        return VariantReconciliationReport(
            root=root,
            diagnostics=tuple(diagnostics),
            orphan_artifacts=tuple(orphan_artifacts),
            unresolved=tuple(dict.fromkeys(unresolved)),
            persistence_reports=tuple(persistence_reports),
            errors=tuple(errors),
        )

    def process_sample(
        self,
        *,
        sample_id: str,
        problem_id: str,
        split: str,
        original_source: str,
        original_source_path: str | Path,
        seed: int,
    ) -> VariantPipelineSampleResult:
        """Process one original sample."""

        reconciliation_report = self.reconcile()
        if not reconciliation_report.succeeded:
            raise VariantReconciliationError(
                "Variant recovery failed closed: "
                + "; ".join(reconciliation_report.errors)
            )

        generation_result = self.generator.generate(
            original_sample_id=sample_id,
            original_source=original_source,
            seed=seed,
        )

        sample_result = VariantPipelineSampleResult(
            generation_result=generation_result,
            reconciliation_report=reconciliation_report,
        )

        self.report.add_result(
            generation_result,
            split=split,
        )

        for variant in generation_result.accepted_variants:
            persistence_result = self._persist_variant(
                variant=variant,
                problem_id=problem_id,
                split=split,
                original_source_path=original_source_path,
            )

            sample_result.persistence_results.append(
                persistence_result
            )

        return sample_result

    def _persist_variant(
        self,
        *,
        variant: GeneratedVariant,
        problem_id: str,
        split: str,
        original_source_path: str | Path,
    ) -> VariantPersistenceResult:
        """Write one variant and register it."""

        transaction_id = uuid.uuid4().hex
        source_path: Path | None = None
        written = False
        entry: _VariantJournalEntry | None = None
        journal_created = False
        written_state_persisted = False
        register_completed = False
        stage = VariantPersistenceStage.WRITE

        try:
            root = self._artifact_root()
            build_path = getattr(self.writer, "build_path", None)
            if root is None or not callable(build_path):
                raise TypeError(
                    "Variant writer must expose variants_root and build_path."
                )

            source_path = Path(
                build_path(
                    problem_id=problem_id,
                    variant_id=variant.variant_id,
                    original_sample_id=variant.original_sample_id,
                )
            ).resolve()
            if not source_path.is_relative_to(root):
                raise ValueError(
                    "Variant output path escapes variants_root."
                )

            payload = _variant_payload(variant)
            expected_sha256 = hashlib.sha256(payload).hexdigest()
            record = VariantRegistryRecord(
                variant_id=variant.variant_id,
                original_sample_id=variant.original_sample_id,
                problem_id=problem_id,
                split=split,
                variant_index=variant.variant_index,
                transformation_type=variant.transformation_type,
                generation_seed=variant.generation_seed,
                validator_version=self.validator_version,
                validation_status="PASS",
                source_path=str(source_path),
                original_source_path=str(
                    Path(original_source_path).resolve()
                ),
                source_hash=expected_sha256,
                created_at=self.registry.utc_now_iso(),
            )

            entry = _VariantJournalEntry(
                transaction_id=transaction_id,
                state=VariantPersistenceState.PENDING,
                artifact_path=source_path,
                expected_sha256=expected_sha256,
                registry_record=record,
            )
            stage = VariantPersistenceStage.JOURNAL
            _persist_variant_journal(
                entry,
                collision_mode=CollisionMode.FAIL_IF_EXISTS,
            )
            journal_created = True

            stage = VariantPersistenceStage.WRITE
            returned_path = Path(
                self.writer.write_variant(
                    variant=variant,
                    problem_id=problem_id,
                )
            ).resolve()
            if returned_path != source_path:
                raise ValueError(
                    "Variant writer returned a path different from its "
                    "planned destination."
                )

            stage = VariantPersistenceStage.HASH_VERIFICATION
            artifact_identity, actual_sha256 = _file_identity_and_sha256(
                source_path
            )
            entry = replace(
                entry,
                artifact_identity=artifact_identity,
            )
            if actual_sha256 != expected_sha256:
                raise ValueError(
                    "Written artifact SHA-256 does not match generated content."
                )
            written = True

            entry = replace(entry, state=VariantPersistenceState.WRITTEN)
            stage = VariantPersistenceStage.JOURNAL
            _persist_variant_journal(
                entry,
                collision_mode=CollisionMode.REPLACE,
            )
            written_state_persisted = True

            stage = VariantPersistenceStage.HASH_VERIFICATION
            reported_sha256 = self.registry.compute_sha256(source_path)
            rechecked_identity, rechecked_sha256 = (
                _file_identity_and_sha256(
                    source_path,
                    artifact_identity,
                )
            )
            if (
                not isinstance(reported_sha256, str)
                or len(reported_sha256) != 64
                or any(
                    character not in "0123456789abcdefABCDEF"
                    for character in reported_sha256
                )
                or reported_sha256.lower() != actual_sha256
                or rechecked_identity != artifact_identity
                or rechecked_sha256 != expected_sha256
            ):
                raise ValueError(
                    "Registry SHA-256 verification does not match the "
                    "artifact file object."
                )

            stage = VariantPersistenceStage.REGISTRY
            self.registry.register(record)
            register_completed = True

            registered_entry = replace(
                entry,
                state=VariantPersistenceState.REGISTERED,
            )
            stage = VariantPersistenceStage.JOURNAL
            _persist_variant_journal(
                registered_entry,
                collision_mode=CollisionMode.REPLACE,
            )
            entry = registered_entry

            return VariantPersistenceResult(
                variant_id=variant.variant_id,
                written=True,
                registered=True,
                source_path=str(source_path),
                transaction_id=transaction_id,
                state=VariantPersistenceState.REGISTERED,
            )

        except Exception as exc:
            if isinstance(exc, VariantRegistryHashError):
                stage = VariantPersistenceStage.HASH_VERIFICATION

            registered = False
            state = VariantPersistenceState.FAILED
            secondary_error = None

            if entry is not None and journal_created:
                if (
                    entry.state is VariantPersistenceState.WRITTEN
                    and stage in (
                        VariantPersistenceStage.REGISTRY,
                        VariantPersistenceStage.JOURNAL,
                        VariantPersistenceStage.HASH_VERIFICATION,
                    )
                ):
                    artifact_verified, verification_error = (
                        self._verify_journaled_artifact(entry, root)
                        if root is not None
                        else (False, "Variant output root is unavailable.")
                    )
                    if not artifact_verified:
                        registry_status = "unavailable"
                        secondary_error = (
                            "Artifact verification failed after registry "
                            f"operation: {verification_error}"
                        )
                    else:
                        try:
                            registry_status, _ = (
                                self._registry_record_status(
                                    entry.registry_record
                                )
                            )
                        except Exception as registry_exc:
                            registry_status = "unavailable"
                            secondary_error = (
                                "Registry reconciliation failed: "
                                f"{registry_exc}"
                            )

                    if registry_status == "exact":
                        verified_again, reason = (
                            self._verify_journaled_artifact(
                                entry,
                                root,
                            )
                            if root is not None
                            else (False, "Variant output root is unavailable.")
                        )
                        if not verified_again:
                            secondary_error = (
                                "Artifact changed while reconciling registry "
                                f"result: {reason}"
                            )
                            state = VariantPersistenceState.UNKNOWN
                        else:
                            try:
                                registered_entry = replace(
                                    entry,
                                    state=VariantPersistenceState.REGISTERED,
                                )
                                _persist_variant_journal(
                                    registered_entry,
                                    collision_mode=CollisionMode.REPLACE,
                                )
                                entry = registered_entry
                                registered = True
                                state = VariantPersistenceState.REGISTERED
                            except Exception as journal_exc:
                                secondary_error = (
                                    f"Verified registry row, but journal "
                                    f"update failed: {journal_exc}"
                                )
                                state = VariantPersistenceState.UNKNOWN
                    elif registry_status == "conflict":
                        state = VariantPersistenceState.UNKNOWN
                    elif registry_status == "missing":
                        state = (
                            VariantPersistenceState.UNKNOWN
                            if (
                                (
                                    stage
                                    is VariantPersistenceStage.HASH_VERIFICATION
                                    and not written_state_persisted
                                )
                                or (
                                    stage
                                    is VariantPersistenceStage.JOURNAL
                                    and (
                                        register_completed
                                        or not written_state_persisted
                                    )
                                )
                            )
                            else VariantPersistenceState.WRITTEN
                        )
                    else:
                        state = VariantPersistenceState.UNKNOWN
                else:
                    artifact_exists = False
                    if source_path is not None:
                        try:
                            source_path.lstat()
                            artifact_exists = True
                        except FileNotFoundError:
                            artifact_exists = False
                        except OSError as stat_exc:
                            artifact_exists = True
                            secondary_error = (
                                f"Could not inspect artifact after failure: "
                                f"{stat_exc}"
                            )

                    state = (
                        VariantPersistenceState.UNKNOWN
                        if artifact_exists
                        else VariantPersistenceState.FAILED
                    )

                if state is not entry.state:
                    try:
                        updated_entry = replace(entry, state=state)
                        _persist_variant_journal(
                            updated_entry,
                            collision_mode=CollisionMode.REPLACE,
                        )
                        entry = updated_entry
                    except Exception as journal_exc:
                        state = VariantPersistenceState.UNKNOWN
                        secondary_error = (
                            f"Could not persist failure state: {journal_exc}"
                        )

            cause = (
                exc.__cause__
                if exc.__cause__ is not None
                else exc.__context__
            )
            error_details = VariantPersistenceError(
                error_type=type(exc).__name__,
                stage=stage,
                transaction_id=transaction_id,
                artifact_path=(
                    str(source_path) if source_path is not None else None
                ),
                message=(
                    f"{exc}; {secondary_error}"
                    if secondary_error is not None
                    else str(exc)
                ),
                original_exception=exc,
                cause=cause,
            )
            return VariantPersistenceResult(
                variant_id=variant.variant_id,
                written=written,
                registered=registered,
                source_path=(
                    str(source_path) if source_path is not None else None
                ),
                error=(
                    f"{type(exc).__name__}: {exc}"
                    + (
                        f"; {secondary_error}"
                        if secondary_error is not None
                        else ""
                    )
                ),
                transaction_id=transaction_id,
                error_details=error_details,
                state=state,
            )
