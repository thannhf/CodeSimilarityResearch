
from __future__ import annotations

import csv
import hashlib
from dataclasses import dataclass
from pathlib import Path

from src.data.canonical_metadata import (
    CANONICAL_METADATA_FIELDS,
    CanonicalMetadataError,
    CanonicalSampleMetadata,
    VALID_SPLITS,
    adapt_legacy_metadata_rows,
    normalize_language,
    normalize_source_path,
    normalize_split,
    validate_metadata_collection,
)
class VariantSourceLoaderError(Exception):
    """Base error for source loader."""


class SourceMetadataError(VariantSourceLoaderError):
    """Metadata or split data is invalid."""


class SourceFileLoadError(VariantSourceLoaderError):
    """Source file cannot be loaded."""


@dataclass(frozen=True)
class LoadedSample:
    sample_id: str
    problem_id: str
    filename: str
    language: str
    split: str
    source_path: Path
    source_text: str
    file_size_bytes: int
    source_id: str | None = None
    original_sample_id: str | None = None
    sha256: str | None = None
    schema_version: str | None = None


class VariantSourceLoader:
    """Load valid source samples and join them with split assignments."""

    REQUIRED_METADATA_COLUMNS = {
        "sample_id",
        "problem_id",
        "filename",
        "language",
        "source_path",
        "file_size_bytes",
        "status",
    }

    REQUIRED_SPLIT_COLUMNS = {
        "sample_id",
        "split",
    }

    def __init__(
        self,
        metadata_path: Path | str,
        splits_path: Path | str | None,
        source_root: Path | str,
        language: str | None = None,
    ) -> None:
        self.metadata_path = Path(metadata_path)
        self.splits_path = (
            Path(splits_path) if splits_path is not None else None
        )
        self.source_root = Path(source_root).resolve()
        self.language = (
            normalize_language(language) if language is not None else None
        )

    @staticmethod
    def _read_csv(path: Path) -> list[dict[str, str]]:
        if not path.is_file():
            raise SourceMetadataError(
                f"CSV file not found: {path}"
            )

        try:
            with path.open(
                "r",
                encoding="utf-8-sig",
                newline="",
            ) as file:
                return list(csv.DictReader(file))
        except (OSError, UnicodeError, csv.Error) as exc:
            raise SourceMetadataError(
                f"Cannot read CSV file: {path}"
            ) from exc

    @staticmethod
    def _require_columns(
        rows: list[dict[str, str]],
        required: set[str],
        path: Path,
    ) -> None:
        if not rows:
            raise SourceMetadataError(
                f"CSV contains no records: {path}"
            )

        actual = set(rows[0].keys())
        missing = required - actual

        if missing:
            raise SourceMetadataError(
                f"Missing columns in {path}: {sorted(missing)}"
            )

    @staticmethod
    def _validate_unique_ids(
        rows: list[dict[str, str]],
        field: str,
        source_name: str,
    ) -> None:
        ids = [row[field] for row in rows]

        if len(ids) != len(set(ids)):
            raise SourceMetadataError(
                f"Duplicate {field} in {source_name}."
            )

    def _resolve_source_path(self, relative_path: str) -> Path:
        candidate = (self.source_root / relative_path).resolve()

        # Prevent paths from escaping the source root.
        if not candidate.is_relative_to(self.source_root):
            raise SourceFileLoadError(
                f"Source path escapes source root: {relative_path}"
            )

        return candidate

    def _read_split_assignments(self) -> dict[str, str]:
        if self.splits_path is None:
            raise SourceMetadataError(
                "Legacy metadata requires an explicit split file."
            )

        split_rows = self._read_csv(self.splits_path)
        self._require_columns(
            split_rows,
            self.REQUIRED_SPLIT_COLUMNS,
            self.splits_path,
        )
        self._validate_unique_ids(
            split_rows,
            "sample_id",
            "source splits",
        )

        assignments: dict[str, str] = {}
        for row in split_rows:
            try:
                assignments[row["sample_id"]] = normalize_split(
                    row["split"]
                )
            except CanonicalMetadataError as exc:
                raise SourceMetadataError(str(exc)) from exc
        return assignments

    def load(self) -> list[LoadedSample]:
        metadata_rows = self._read_csv(self.metadata_path)
        if not metadata_rows:
            raise SourceMetadataError(
                f"CSV contains no records: {self.metadata_path}"
            )
        self._validate_unique_ids(
            metadata_rows,
            "sample_id",
            "metadata",
        )

        canonical_columns = set(CANONICAL_METADATA_FIELDS)
        metadata_columns = set(metadata_rows[0])
        if canonical_columns.issubset(metadata_columns):
            try:
                records = [
                    CanonicalSampleMetadata.from_mapping(row)
                    for row in metadata_rows
                ]
                validate_metadata_collection(records)
            except CanonicalMetadataError as exc:
                raise SourceMetadataError(str(exc)) from exc

            if self.language is not None:
                records = [
                    record
                    for record in records
                    if record.language == self.language
                ]
            if self.splits_path is not None and self.splits_path.is_file():
                split_assignments = self._read_split_assignments()
                if split_assignments != {
                    record.sample_id: record.split
                    for record in records
                }:
                    raise SourceMetadataError(
                        "Canonical split values conflict with the "
                        "provided legacy split file."
                    )
        else:
            self._require_columns(
                metadata_rows,
                self.REQUIRED_METADATA_COLUMNS,
                self.metadata_path,
            )
            split_assignments = self._read_split_assignments()

            valid_metadata = [
                row
                for row in metadata_rows
                if row["status"].strip().lower() == "success"
            ]
            if self.language is not None:
                try:
                    valid_metadata = [
                        row
                        for row in valid_metadata
                        if normalize_language(row["language"])
                        == self.language
                    ]
                except CanonicalMetadataError as exc:
                    raise SourceMetadataError(str(exc)) from exc
            valid_ids = {row["sample_id"] for row in valid_metadata}
            if valid_ids != set(split_assignments):
                raise SourceMetadataError(
                    "Legacy successful metadata IDs and explicit split "
                    "assignments do not match."
                )

            for row in valid_metadata:
                try:
                    relative_path = normalize_source_path(
                        row["source_path"]
                    )
                except CanonicalMetadataError as exc:
                    raise SourceMetadataError(str(exc)) from exc
                source_path = self._resolve_source_path(relative_path)
                if not source_path.is_file():
                    raise SourceFileLoadError(
                        f"Source file not found: {source_path}"
                    )

            try:
                records = adapt_legacy_metadata_rows(
                    valid_metadata,
                    split_by_sample=split_assignments,
                    source_root=self.source_root,
                )
            except CanonicalMetadataError as exc:
                raise SourceMetadataError(str(exc)) from exc

        loaded_samples: list[LoadedSample] = []
        for record in records:
            if record.status != "success":
                continue

            source_path = self._resolve_source_path(record.source_path)
            try:
                source_bytes = source_path.read_bytes()
                source_text = source_bytes.decode("utf-8")
            except FileNotFoundError as exc:
                raise SourceFileLoadError(
                    f"Source file not found: {source_path}"
                ) from exc
            except (OSError, UnicodeError) as exc:
                raise SourceFileLoadError(
                    f"Cannot read source file: {source_path}"
                ) from exc

            actual_sha256 = hashlib.sha256(source_bytes).hexdigest()
            if actual_sha256 != record.sha256:
                raise SourceFileLoadError(
                    f"SHA-256 mismatch for sample {record.sample_id}."
                )

            loaded_samples.append(
                LoadedSample(
                    sample_id=record.sample_id,
                    problem_id=record.problem_id,
                    filename=Path(record.source_path).name,
                    language=record.language,
                    split=record.split,
                    source_path=source_path,
                    source_text=source_text,
                    file_size_bytes=len(source_bytes),
                    source_id=record.source_id,
                    original_sample_id=record.original_sample_id,
                    sha256=record.sha256,
                    schema_version=record.schema_version,
                )
            )

        loaded_samples.sort(
            key=lambda sample: (
                sample.problem_id,
                sample.sample_id,
            )
        )

        return loaded_samples
