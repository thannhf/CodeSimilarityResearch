from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any


CANONICAL_SCHEMA_VERSION = "1.0.0"
CANONICAL_METADATA_FIELDS = (
    "sample_id",
    "problem_id",
    "source_id",
    "original_sample_id",
    "language",
    "split",
    "source_path",
    "status",
    "sha256",
    "schema_version",
)
VALID_LANGUAGES = frozenset({"C", "CPP"})
VALID_SPLITS = frozenset({"train", "validation", "test"})
VALID_STATUSES = frozenset({"success", "failed"})
_SHA256_PATTERN = re.compile(r"^[0-9a-fA-F]{64}$")
_WINDOWS_DRIVE_PATTERN = re.compile(r"^[A-Za-z]:")


class CanonicalMetadataError(ValueError):
    """Canonical sample metadata is invalid or incomplete."""


def normalize_language(value: Any) -> str:
    if not isinstance(value, str):
        raise CanonicalMetadataError("language must be a string.")

    normalized = value.strip().upper()
    if normalized in {"C++", "CXX"}:
        normalized = "CPP"

    if normalized not in VALID_LANGUAGES:
        raise CanonicalMetadataError(
            f"Unsupported language: {value!r}."
        )
    return normalized


def normalize_split(value: Any) -> str:
    if not isinstance(value, str):
        raise CanonicalMetadataError("split must be a string.")

    normalized = value.strip().lower()
    if normalized not in VALID_SPLITS:
        raise CanonicalMetadataError(f"Invalid split: {value!r}.")
    return normalized


def normalize_source_path(value: Any) -> str:
    if not isinstance(value, str):
        raise CanonicalMetadataError("source_path must be a string.")

    raw_path = value.strip()
    if not raw_path or "\x00" in raw_path:
        raise CanonicalMetadataError("source_path must not be empty.")

    posix_path = raw_path.replace("\\", "/")
    if (
        posix_path.startswith("/")
        or _WINDOWS_DRIVE_PATTERN.match(posix_path)
    ):
        raise CanonicalMetadataError(
            f"source_path must be relative: {value!r}."
        )

    path = PurePosixPath(posix_path)
    if ".." in path.parts:
        raise CanonicalMetadataError(
            f"source_path contains a parent traversal: {value!r}."
        )

    normalized = path.as_posix()
    if normalized in ("", "."):
        raise CanonicalMetadataError("source_path must name a file.")
    return normalized


def normalize_status(value: Any) -> str:
    if not isinstance(value, str):
        raise CanonicalMetadataError("status must be a string.")

    normalized = value.strip().lower()
    if normalized not in VALID_STATUSES:
        raise CanonicalMetadataError(f"Invalid status: {value!r}.")
    return normalized


def normalize_sha256(value: Any) -> str:
    if not isinstance(value, str):
        raise CanonicalMetadataError("sha256 must be a string.")

    normalized = value.strip()
    if not _SHA256_PATTERN.fullmatch(normalized):
        raise CanonicalMetadataError(
            "sha256 must be a 64-character hexadecimal digest."
        )
    return normalized.lower()


def _required_identifier(value: Any, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CanonicalMetadataError(
            f"{field} must be a non-empty string."
        )
    return value.strip()


@dataclass(frozen=True)
class CanonicalSampleMetadata:
    sample_id: str
    problem_id: str
    source_id: str
    original_sample_id: str | None
    language: str
    split: str
    source_path: str
    status: str
    sha256: str
    schema_version: str

    @classmethod
    def from_mapping(
        cls,
        row: Mapping[str, Any],
    ) -> CanonicalSampleMetadata:
        missing = set(CANONICAL_METADATA_FIELDS) - set(row)
        if missing:
            raise CanonicalMetadataError(
                f"Missing canonical metadata fields: {sorted(missing)}."
            )

        original_sample_id = row["original_sample_id"]
        if original_sample_id is None or (
            isinstance(original_sample_id, str)
            and not original_sample_id.strip()
        ):
            normalized_original_id = None
        else:
            normalized_original_id = _required_identifier(
                original_sample_id,
                "original_sample_id",
            )

        schema_version = row["schema_version"]
        if schema_version != CANONICAL_SCHEMA_VERSION:
            raise CanonicalMetadataError(
                f"Unsupported schema_version: {schema_version!r}."
            )

        result = cls(
            sample_id=_required_identifier(row["sample_id"], "sample_id"),
            problem_id=_required_identifier(
                row["problem_id"],
                "problem_id",
            ),
            source_id=_required_identifier(row["source_id"], "source_id"),
            original_sample_id=normalized_original_id,
            language=normalize_language(row["language"]),
            split=normalize_split(row["split"]),
            source_path=normalize_source_path(row["source_path"]),
            status=normalize_status(row["status"]),
            sha256=normalize_sha256(row["sha256"]),
            schema_version=schema_version,
        )
        result.validate_invariants()
        return result

    def validate_invariants(self) -> None:
        if self.original_sample_id == self.sample_id:
            raise CanonicalMetadataError(
                "A sample cannot be its own original_sample_id."
            )
        if (
            self.original_sample_id is not None
            and self.source_id == self.original_sample_id
        ):
            raise CanonicalMetadataError(
                "source_id must remain distinct from original_sample_id."
            )

    def to_row(self) -> dict[str, str]:
        return {
            "sample_id": self.sample_id,
            "problem_id": self.problem_id,
            "source_id": self.source_id,
            "original_sample_id": self.original_sample_id or "",
            "language": self.language,
            "split": self.split,
            "source_path": self.source_path,
            "status": self.status,
            "sha256": self.sha256,
            "schema_version": self.schema_version,
        }


def validate_metadata_collection(
    records: Sequence[CanonicalSampleMetadata],
) -> None:
    by_id: dict[str, CanonicalSampleMetadata] = {}
    for record in records:
        record.validate_invariants()
        if record.sample_id in by_id:
            raise CanonicalMetadataError(
                f"Duplicate sample_id: {record.sample_id}."
            )
        by_id[record.sample_id] = record

    for record in records:
        if record.original_sample_id is None:
            continue

        original = by_id.get(record.original_sample_id)
        if original is None:
            raise CanonicalMetadataError(
                f"Missing original sample {record.original_sample_id!r} "
                f"for variant {record.sample_id!r}."
            )
        if original.original_sample_id is not None:
            raise CanonicalMetadataError(
                f"Variant {record.sample_id!r} references a non-original "
                "sample."
            )
        if (
            record.source_id != original.source_id
            or record.problem_id != original.problem_id
            or record.language != original.language
            or record.split != original.split
        ):
            raise CanonicalMetadataError(
                f"Variant {record.sample_id!r} does not preserve its "
                "original's lineage, problem, language, and split."
            )


def adapt_legacy_metadata_rows(
    rows: Sequence[Mapping[str, Any]],
    *,
    split_by_sample: Mapping[str, str],
    source_root: str | Path,
    source_ids_by_sample: Mapping[str, str] | None = None,
) -> list[CanonicalSampleMetadata]:
    """Adapt legacy per-sample rows using explicit split assignments.

    Legacy originals may use their recorded original_path as the lineage
    identity. If it is absent, source_ids_by_sample must provide the mapping.
    Variants must provide both source_id and original_sample_id; this adapter
    never guesses either.
    """
    root = Path(source_root).resolve()
    records: list[CanonicalSampleMetadata] = []
    seen_ids: set[str] = set()

    for row in rows:
        sample_id = _required_identifier(row.get("sample_id"), "sample_id")
        if sample_id in seen_ids:
            raise CanonicalMetadataError(
                f"Duplicate sample_id: {sample_id}."
            )
        seen_ids.add(sample_id)

        row_split = row.get("split")
        mapped_split = split_by_sample.get(sample_id)
        if row_split:
            row_split = normalize_split(row_split)
        if mapped_split:
            mapped_split = normalize_split(mapped_split)
        if row_split and mapped_split and row_split != mapped_split:
            raise CanonicalMetadataError(
                f"Conflicting split values for {sample_id!r}."
            )
        split = row_split or mapped_split
        if not split:
            raise CanonicalMetadataError(
                f"Missing explicit split for {sample_id!r}."
            )

        raw_original_id = row.get("original_sample_id")
        original_sample_id = (
            str(raw_original_id).strip()
            if raw_original_id is not None
            and str(raw_original_id).strip()
            else None
        )
        source_id = row.get("source_id")
        if not source_id and source_ids_by_sample is not None:
            source_id = source_ids_by_sample.get(sample_id)
        if not source_id:
            if original_sample_id is not None:
                raise CanonicalMetadataError(
                    f"Missing source_id for variant {sample_id!r}."
                )
            legacy_original_path = row.get("original_path")
            if not legacy_original_path:
                raise CanonicalMetadataError(
                    f"Missing source lineage for original {sample_id!r}; "
                    "provide source_id or original_path."
                )
            source_id = normalize_source_path(legacy_original_path)

        source_path = normalize_source_path(row.get("source_path"))
        row_sha256 = row.get("sha256")
        if row_sha256:
            sha256 = normalize_sha256(row_sha256)
        else:
            resolved_source = (root / Path(*PurePosixPath(source_path).parts)).resolve()
            if not resolved_source.is_relative_to(root):
                raise CanonicalMetadataError(
                    f"source_path escapes source_root: {source_path!r}."
                )
            try:
                digest = hashlib.sha256()
                with resolved_source.open("rb") as source_file:
                    for chunk in iter(
                        lambda: source_file.read(1024 * 1024),
                        b"",
                    ):
                        digest.update(chunk)
            except OSError as exc:
                raise CanonicalMetadataError(
                    f"Cannot hash legacy source {source_path!r}."
                ) from exc
            sha256 = digest.hexdigest()

        canonical_row = {
            "sample_id": sample_id,
            "problem_id": row.get("problem_id"),
            "source_id": source_id,
            "original_sample_id": original_sample_id,
            "language": row.get("language"),
            "split": split,
            "source_path": source_path,
            "status": row.get("status"),
            "sha256": sha256,
            "schema_version": CANONICAL_SCHEMA_VERSION,
        }
        records.append(CanonicalSampleMetadata.from_mapping(canonical_row))

    validate_metadata_collection(records)
    return records


def adapt_legacy_variant_registry_rows(
    rows: Sequence[Mapping[str, Any]],
    *,
    originals_by_id: Mapping[str, CanonicalSampleMetadata],
    source_root: str | Path,
) -> list[CanonicalSampleMetadata]:
    """Adapt registry rows by inheriting lineage from explicit originals."""
    root = Path(source_root).resolve()
    variants: list[CanonicalSampleMetadata] = []

    for row in rows:
        original_sample_id = _required_identifier(
            row.get("original_sample_id"),
            "original_sample_id",
        )
        original = originals_by_id.get(original_sample_id)
        if original is None or original.original_sample_id is not None:
            raise CanonicalMetadataError(
                f"Missing original metadata for variant "
                f"{row.get('variant_id')!r}."
            )

        raw_path = row.get("source_path")
        if not isinstance(raw_path, str) or not raw_path.strip():
            raise CanonicalMetadataError(
                "Variant registry source_path must be non-empty."
            )
        path = Path(raw_path)
        if path.is_absolute():
            resolved_path = path.resolve()
            if not resolved_path.is_relative_to(root):
                raise CanonicalMetadataError(
                    f"Variant source_path escapes source_root: {raw_path!r}."
                )
            source_path = resolved_path.relative_to(root).as_posix()
        else:
            source_path = normalize_source_path(raw_path)

        status_value = row.get(
            "validation_status",
            row.get("status"),
        )
        if not isinstance(status_value, str):
            raise CanonicalMetadataError(
                "Variant registry validation_status is required."
            )
        normalized_status = status_value.strip().upper()
        if normalized_status == "PASS":
            status = "success"
        elif normalized_status in {"FAIL", "FAILED", "REJECTED"}:
            status = "failed"
        else:
            raise CanonicalMetadataError(
                f"Invalid variant registry status: {status_value!r}."
            )

        record = CanonicalSampleMetadata.from_mapping(
            {
                "sample_id": row.get("variant_id"),
                "problem_id": row.get("problem_id"),
                "source_id": original.source_id,
                "original_sample_id": original_sample_id,
                "language": original.language,
                "split": row.get("split"),
                "source_path": source_path,
                "status": status,
                "sha256": row.get("source_hash"),
                "schema_version": CANONICAL_SCHEMA_VERSION,
            }
        )
        if record.problem_id != original.problem_id:
            raise CanonicalMetadataError(
                f"Variant {record.sample_id!r} has a different "
                "problem_id from its original."
            )

        resolved_source = (root / record.source_path).resolve()
        if not resolved_source.is_relative_to(root):
            raise CanonicalMetadataError(
                f"Variant source_path escapes source_root: "
                f"{record.source_path!r}."
            )
        try:
            digest = hashlib.sha256()
            with resolved_source.open("rb") as source_file:
                for chunk in iter(
                    lambda: source_file.read(1024 * 1024),
                    b"",
                ):
                    digest.update(chunk)
        except OSError as exc:
            raise CanonicalMetadataError(
                f"Cannot read variant source {record.source_path!r}."
            ) from exc
        if digest.hexdigest() != record.sha256:
            raise CanonicalMetadataError(
                f"SHA-256 mismatch for variant {record.sample_id!r}."
            )
        variants.append(record)

    validate_metadata_collection(
        [*originals_by_id.values(), *variants]
    )
    return variants
