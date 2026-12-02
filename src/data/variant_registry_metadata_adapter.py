from __future__ import annotations

import hashlib
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from src.data.canonical_metadata import (
    CanonicalMetadataError,
    CanonicalSampleMetadata,
    adapt_legacy_variant_registry_rows,
    normalize_language,
    normalize_source_path,
    validate_metadata_collection,
)
from src.data.variant_registry import (
    VARIANT_REGISTRY_COLUMNS,
    VariantRegistry,
    VariantRegistryRecord,
    VariantRegistrySchemaError,
)


class VariantRegistryMetadataAdapterError(ValueError):
    """Variant registry data cannot be converted to canonical metadata."""


_OPTIONAL_REGISTRY_FIELDS = {"language"}
_REQUIRED_REGISTRY_FIELDS = set(VARIANT_REGISTRY_COLUMNS)


def _resolve_registry_path(
    raw_path: Any,
    source_root: Path,
    field_name: str,
) -> Path:
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise VariantRegistryMetadataAdapterError(
            f"{field_name} must be a non-empty path."
        )

    try:
        path = Path(raw_path)
        if path.is_absolute():
            resolved = path.resolve()
        else:
            normalized = normalize_source_path(raw_path)
            resolved = (
                source_root / Path(*normalized.split("/"))
            ).resolve()
    except (CanonicalMetadataError, OSError, RuntimeError, ValueError) as exc:
        raise VariantRegistryMetadataAdapterError(
            f"Invalid {field_name}: {raw_path!r}."
        ) from exc

    if not resolved.is_relative_to(source_root):
        raise VariantRegistryMetadataAdapterError(
            f"{field_name} escapes source_root: {raw_path!r}."
        )
    return resolved


def _sha256(path: Path, field_name: str) -> str:
    try:
        digest = hashlib.sha256()
        with path.open("rb") as source_file:
            for chunk in iter(
                lambda: source_file.read(1024 * 1024),
                b"",
            ):
                digest.update(chunk)
    except OSError as exc:
        raise VariantRegistryMetadataAdapterError(
            f"Cannot read {field_name}: {path}."
        ) from exc
    return digest.hexdigest()


def _validate_registry_record(row: Mapping[str, Any]) -> None:
    fields = set(row)
    missing = _REQUIRED_REGISTRY_FIELDS - fields
    unexpected = fields - (
        _REQUIRED_REGISTRY_FIELDS | _OPTIONAL_REGISTRY_FIELDS
    )
    if missing or unexpected:
        raise VariantRegistryMetadataAdapterError(
            "Invalid registry record fields: "
            f"missing={sorted(missing)}, unexpected={sorted(unexpected)}."
        )

    try:
        record = VariantRegistryRecord(
            variant_id=row["variant_id"],
            original_sample_id=row["original_sample_id"],
            problem_id=row["problem_id"],
            split=row["split"],
            variant_index=int(row["variant_index"]),
            transformation_type=row["transformation_type"],
            generation_seed=int(row["generation_seed"]),
            validator_version=row["validator_version"],
            validation_status=row["validation_status"],
            source_path=row["source_path"],
            original_source_path=row["original_source_path"],
            source_hash=row["source_hash"],
            created_at=row["created_at"],
        )
        VariantRegistry._validate_record(record)
    except (
        TypeError,
        ValueError,
        KeyError,
        VariantRegistrySchemaError,
    ) as exc:
        raise VariantRegistryMetadataAdapterError(
            f"Invalid variant registry record: {exc}"
        ) from exc


def adapt_variant_registry_records(
    rows: Sequence[Mapping[str, Any]],
    *,
    originals_by_id: Mapping[str, CanonicalSampleMetadata],
    source_root: str | Path,
) -> list[CanonicalSampleMetadata]:
    """Validate registry records and convert them to canonical variants."""
    root = Path(source_root).resolve()
    originals = list(originals_by_id.values())

    try:
        validate_metadata_collection(originals)
    except CanonicalMetadataError as exc:
        raise VariantRegistryMetadataAdapterError(
            f"Invalid canonical originals: {exc}"
        ) from exc

    for key, original in originals_by_id.items():
        if key != original.sample_id or original.original_sample_id is not None:
            raise VariantRegistryMetadataAdapterError(
                f"Invalid canonical original mapping for {key!r}."
            )
        if original.status != "success":
            raise VariantRegistryMetadataAdapterError(
                f"Original {key!r} is not successful."
            )

        original_path = _resolve_registry_path(
            original.source_path,
            root,
            "canonical original source_path",
        )
        if not original_path.is_file():
            raise VariantRegistryMetadataAdapterError(
                f"Canonical original artifact is missing: {original_path}."
            )
        if _sha256(original_path, "canonical original artifact") != original.sha256:
            raise VariantRegistryMetadataAdapterError(
                f"SHA-256 mismatch for original {original.sample_id!r}."
            )

    seen_variant_ids: set[str] = set()
    seen_indexes: set[tuple[str, int]] = set()
    for row in rows:
        _validate_registry_record(row)
        variant_id = row["variant_id"]
        original_id = row["original_sample_id"]
        if variant_id in seen_variant_ids:
            raise VariantRegistryMetadataAdapterError(
                f"Duplicate variant_id: {variant_id!r}."
            )
        seen_variant_ids.add(variant_id)

        index_key = (original_id, int(row["variant_index"]))
        if index_key in seen_indexes:
            raise VariantRegistryMetadataAdapterError(
                f"Duplicate variant index for original {original_id!r}."
            )
        seen_indexes.add(index_key)

        original = originals_by_id.get(original_id)
        if original is None:
            raise VariantRegistryMetadataAdapterError(
                f"Missing canonical original {original_id!r} "
                f"for variant {variant_id!r}."
            )
        if row["problem_id"] != original.problem_id:
            raise VariantRegistryMetadataAdapterError(
                f"Problem mismatch for variant {variant_id!r}."
            )
        if row["split"] != original.split:
            raise VariantRegistryMetadataAdapterError(
                f"Split mismatch for variant {variant_id!r}."
            )
        if "language" in row:
            try:
                registry_language = normalize_language(row["language"])
            except CanonicalMetadataError as exc:
                raise VariantRegistryMetadataAdapterError(
                    f"Invalid language for variant {variant_id!r}."
                ) from exc
            if registry_language != original.language:
                raise VariantRegistryMetadataAdapterError(
                    f"Language mismatch for variant {variant_id!r}."
                )

        expected_original_path = _resolve_registry_path(
            original.source_path,
            root,
            "canonical original source_path",
        )
        registered_original_path = _resolve_registry_path(
            row["original_source_path"],
            root,
            "registry original_source_path",
        )
        if registered_original_path != expected_original_path:
            raise VariantRegistryMetadataAdapterError(
                f"Original source path mismatch for variant "
                f"{variant_id!r}."
            )

    try:
        return adapt_legacy_variant_registry_rows(
            rows,
            originals_by_id=originals_by_id,
            source_root=root,
        )
    except CanonicalMetadataError as exc:
        raise VariantRegistryMetadataAdapterError(str(exc)) from exc


def adapt_variant_registry_file(
    registry_path: str | Path,
    *,
    originals_by_id: Mapping[str, CanonicalSampleMetadata],
    source_root: str | Path,
) -> list[CanonicalSampleMetadata]:
    """Read the registered variant CSV and convert its records."""
    path = Path(registry_path)
    if not path.is_file():
        raise VariantRegistryMetadataAdapterError(
            f"Variant registry does not exist: {path}."
        )

    try:
        rows = VariantRegistry(path).read_all()
    except (OSError, ValueError, VariantRegistrySchemaError) as exc:
        raise VariantRegistryMetadataAdapterError(
            f"Cannot read variant registry: {path}."
        ) from exc

    return adapt_variant_registry_records(
        rows,
        originals_by_id=originals_by_id,
        source_root=source_root,
    )
