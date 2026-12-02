from __future__ import annotations

from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from src.data.canonical_metadata import (
    CANONICAL_METADATA_FIELDS,
    CanonicalMetadataError,
    CanonicalSampleMetadata,
    validate_metadata_collection,
)
from src.data.variant_registry_metadata_adapter import (
    adapt_variant_registry_file,
)


class NegativePairMetadataError(ValueError):
    """Metadata is incomplete or inconsistent for negative generation."""


def _canonicalize(sample: Any) -> CanonicalSampleMetadata:
    if isinstance(sample, CanonicalSampleMetadata):
        sample = sample.to_row()

    if isinstance(sample, Mapping):
        row = sample
    else:
        row = {
            field: getattr(sample, field)
            for field in CANONICAL_METADATA_FIELDS
            if hasattr(sample, field)
        }

    try:
        return CanonicalSampleMetadata.from_mapping(row)
    except CanonicalMetadataError as exc:
        raise NegativePairMetadataError(str(exc)) from exc


def normalize_negative_pair_metadata(
    samples: Iterable[Any],
    *,
    metadata_context: Iterable[Any] = (),
) -> list[CanonicalSampleMetadata]:
    """Normalize endpoints and validate their original/variant relationships."""
    normalized_samples = [_canonicalize(sample) for sample in samples]
    normalized_context = [
        _canonicalize(sample) for sample in metadata_context
    ]

    by_id: dict[str, CanonicalSampleMetadata] = {}
    for record in [*normalized_context, *normalized_samples]:
        existing = by_id.get(record.sample_id)
        if existing is not None and existing != record:
            raise NegativePairMetadataError(
                f"Conflicting metadata for sample_id {record.sample_id!r}."
            )
        by_id[record.sample_id] = record

    try:
        validate_metadata_collection(list(by_id.values()))
    except CanonicalMetadataError as exc:
        raise NegativePairMetadataError(str(exc)) from exc

    return normalized_samples


def load_negative_pair_metadata(
    original_rows: Iterable[Mapping[str, Any]],
    *,
    variant_registry_path: str | Path,
    source_root: str | Path,
) -> dict[str, CanonicalSampleMetadata]:
    """Load canonical originals and variants from UPDATE-02 registry data."""
    originals = [
        _canonicalize(row)
        for row in original_rows
    ]
    originals_by_id = {record.sample_id: record for record in originals}
    if len(originals_by_id) != len(originals):
        raise NegativePairMetadataError(
            "Duplicate sample_id in canonical original metadata."
        )
    if any(record.original_sample_id is not None for record in originals):
        raise NegativePairMetadataError(
            "Original metadata input contains a variant."
        )

    try:
        validate_metadata_collection(originals)
        variants = adapt_variant_registry_file(
            variant_registry_path,
            originals_by_id=originals_by_id,
            source_root=source_root,
        )
        complete_records = [*originals, *variants]
        validate_metadata_collection(complete_records)
    except (CanonicalMetadataError, ValueError) as exc:
        raise NegativePairMetadataError(str(exc)) from exc

    return {
        record.sample_id: record
        for record in complete_records
    }


