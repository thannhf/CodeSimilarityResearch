import csv
import hashlib

import pytest

from src.data.canonical_metadata import (
    CANONICAL_SCHEMA_VERSION,
    CanonicalSampleMetadata,
)
from src.data.variant_registry import VARIANT_REGISTRY_COLUMNS
from src.data.variant_registry_metadata_adapter import (
    VariantRegistryMetadataAdapterError,
    adapt_variant_registry_file,
    adapt_variant_registry_records,
)


def make_registry_inputs(tmp_path):
    root = tmp_path / "source-root"
    original_path = root / "sources" / "1" / "original.cpp"
    variant_path = root / "variants" / "1" / "original_v001.txt"
    original_path.parent.mkdir(parents=True)
    variant_path.parent.mkdir(parents=True)
    original_bytes = b"int main() { return 0; }\n"
    variant_bytes = b"int main() { return 1; }\n"
    original_path.write_bytes(original_bytes)
    variant_path.write_bytes(variant_bytes)

    original = CanonicalSampleMetadata.from_mapping(
        {
            "sample_id": "original",
            "problem_id": "1",
            "source_id": "lineage-1",
            "original_sample_id": None,
            "language": "CPP",
            "split": "train",
            "source_path": "sources/1/original.cpp",
            "status": "success",
            "sha256": hashlib.sha256(original_bytes).hexdigest(),
            "schema_version": CANONICAL_SCHEMA_VERSION,
        }
    )
    row = {
        "variant_id": "original_v001",
        "original_sample_id": "original",
        "problem_id": "1",
        "split": "train",
        "variant_index": "1",
        "transformation_type": "whitespace",
        "generation_seed": "42",
        "validator_version": "v1",
        "validation_status": "PASS",
        "source_path": str(variant_path),
        "original_source_path": str(original_path),
        "source_hash": hashlib.sha256(variant_bytes).hexdigest(),
        "created_at": "2026-01-02T03:04:05Z",
    }
    return root, original, row, variant_bytes


def test_converts_registry_file_to_canonical_metadata(tmp_path):
    root, original, row, _ = make_registry_inputs(tmp_path)
    registry_path = tmp_path / "variant_registry.csv"
    with registry_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=VARIANT_REGISTRY_COLUMNS)
        writer.writeheader()
        writer.writerow(row)

    [variant] = adapt_variant_registry_file(
        registry_path,
        originals_by_id={"original": original},
        source_root=root,
    )

    assert variant.sample_id == row["variant_id"]
    assert variant.original_sample_id == "original"
    assert variant.source_id == original.source_id
    assert variant.problem_id == original.problem_id
    assert variant.language == original.language
    assert variant.split == original.split
    assert variant.source_path == "variants/1/original_v001.txt"
    assert variant.sha256 == row["source_hash"]
    assert variant.schema_version == CANONICAL_SCHEMA_VERSION


def test_rejects_missing_original(tmp_path):
    root, _, row, _ = make_registry_inputs(tmp_path)

    with pytest.raises(
        VariantRegistryMetadataAdapterError,
        match="Missing canonical original",
    ):
        adapt_variant_registry_records(
            [row],
            originals_by_id={},
            source_root=root,
        )


def test_rejects_invalid_artifact_path(tmp_path):
    root, original, row, _ = make_registry_inputs(tmp_path)
    row["source_path"] = "../outside.txt"

    with pytest.raises(
        VariantRegistryMetadataAdapterError,
        match="parent traversal",
    ):
        adapt_variant_registry_records(
            [row],
            originals_by_id={"original": original},
            source_root=root,
        )


def test_rejects_artifact_hash_mismatch(tmp_path):
    root, original, row, _ = make_registry_inputs(tmp_path)
    row["source_hash"] = "0" * 64

    with pytest.raises(
        VariantRegistryMetadataAdapterError,
        match="SHA-256 mismatch",
    ):
        adapt_variant_registry_records(
            [row],
            originals_by_id={"original": original},
            source_root=root,
        )


def test_rejects_missing_variant_artifact(tmp_path):
    root, original, row, _ = make_registry_inputs(tmp_path)
    (root / "variants" / "1" / "original_v001.txt").unlink()

    with pytest.raises(
        VariantRegistryMetadataAdapterError,
        match="Cannot read variant source",
    ):
        adapt_variant_registry_records(
            [row],
            originals_by_id={"original": original},
            source_root=root,
        )


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("language", "C", "Language mismatch"),
        ("split", "validation", "Split mismatch"),
    ],
)
def test_rejects_original_language_or_split_mismatch(
    tmp_path,
    field,
    value,
    message,
):
    root, original, row, _ = make_registry_inputs(tmp_path)
    row[field] = value

    with pytest.raises(
        VariantRegistryMetadataAdapterError,
        match=message,
    ):
        adapt_variant_registry_records(
            [row],
            originals_by_id={"original": original},
            source_root=root,
        )


def test_rejects_duplicate_variant_ids(tmp_path):
    root, original, row, _ = make_registry_inputs(tmp_path)

    with pytest.raises(
        VariantRegistryMetadataAdapterError,
        match="Duplicate variant_id",
    ):
        adapt_variant_registry_records(
            [row, dict(row)],
            originals_by_id={"original": original},
            source_root=root,
        )


def test_rejects_registry_original_path_conflict(tmp_path):
    root, original, row, _ = make_registry_inputs(tmp_path)
    row["original_source_path"] = str(root / "sources" / "1" / "other.cpp")

    with pytest.raises(
        VariantRegistryMetadataAdapterError,
        match="Original source path mismatch",
    ):
        adapt_variant_registry_records(
            [row],
            originals_by_id={"original": original},
            source_root=root,
        )
