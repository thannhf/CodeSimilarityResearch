import hashlib

import pytest

from src.data.canonical_metadata import (
    CANONICAL_SCHEMA_VERSION,
    CanonicalMetadataError,
    CanonicalSampleMetadata,
    adapt_legacy_metadata_rows,
    adapt_legacy_variant_registry_rows,
    normalize_language,
    normalize_source_path,
    normalize_split,
    validate_metadata_collection,
)


def original_row(**updates):
    row = {
        "sample_id": "sample-1",
        "problem_id": "problem-1",
        "source_id": "lineage-1",
        "original_sample_id": None,
        "language": "CPP",
        "split": "train",
        "source_path": "source/problem-1/sample.cpp",
        "status": "success",
        "sha256": "a" * 64,
        "schema_version": CANONICAL_SCHEMA_VERSION,
    }
    row.update(updates)
    return row


def test_normalizers_produce_canonical_values():
    assert normalize_language(" cpp ") == "CPP"
    assert normalize_language("C++") == "CPP"
    assert normalize_language("c") == "C"
    assert normalize_split(" Validation ") == "validation"
    assert (
        normalize_source_path(r"source\problem-1\.\sample.cpp")
        == "source/problem-1/sample.cpp"
    )


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("sample_id", "", "sample_id"),
        ("problem_id", " ", "problem_id"),
        ("source_id", "", "source_id"),
        ("language", "java", "language"),
        ("split", "dev", "split"),
        ("source_path", "../outside.cpp", "traversal"),
        ("source_path", r"C:\source\sample.cpp", "relative"),
        ("status", "pending", "status"),
        ("sha256", "xyz", "sha256"),
        ("schema_version", "2.0.0", "schema_version"),
    ],
)
def test_canonical_record_rejects_invalid_fields(field, value, message):
    with pytest.raises(CanonicalMetadataError, match=message):
        CanonicalSampleMetadata.from_mapping(original_row(**{field: value}))


def test_canonical_record_requires_every_schema_field():
    row = original_row()
    del row["original_sample_id"]

    with pytest.raises(CanonicalMetadataError, match="original_sample_id"):
        CanonicalSampleMetadata.from_mapping(row)


def test_original_and_variant_lineage_are_distinct():
    original = CanonicalSampleMetadata.from_mapping(original_row())
    variant = CanonicalSampleMetadata.from_mapping(
        original_row(
            sample_id="sample-1_v001",
            original_sample_id="sample-1",
        )
    )

    validate_metadata_collection([original, variant])
    assert original.original_sample_id is None
    assert variant.original_sample_id == "sample-1"
    assert variant.source_id == original.source_id

    with pytest.raises(CanonicalMetadataError, match="distinct"):
        CanonicalSampleMetadata.from_mapping(
            original_row(
                sample_id="sample-1_v002",
                source_id="sample-1",
                original_sample_id="sample-1",
            )
        )


def test_collection_rejects_duplicate_ids_and_missing_original():
    record = CanonicalSampleMetadata.from_mapping(original_row())
    with pytest.raises(CanonicalMetadataError, match="Duplicate sample_id"):
        validate_metadata_collection([record, record])

    orphan = CanonicalSampleMetadata.from_mapping(
        original_row(
            sample_id="sample-1_v001",
            original_sample_id="missing-original",
        )
    )
    with pytest.raises(CanonicalMetadataError, match="Missing original"):
        validate_metadata_collection([orphan])


def test_legacy_adapter_requires_explicit_split_and_preserves_lineage(
    tmp_path,
):
    source_path = tmp_path / "source" / "1" / "one.cpp"
    source_path.parent.mkdir(parents=True)
    source_bytes = b"int main() { return 0; }\n"
    source_path.write_bytes(source_bytes)
    legacy_row = {
        "sample_id": "legacy-1",
        "problem_id": "1",
        "language": "cpp",
        "source_path": r"source\1\one.cpp",
        "original_path": r"ProgramData\1\one.cpp",
        "status": "success",
    }

    with pytest.raises(CanonicalMetadataError, match="split"):
        adapt_legacy_metadata_rows(
            [legacy_row],
            split_by_sample={},
            source_root=tmp_path,
        )

    [record] = adapt_legacy_metadata_rows(
        [legacy_row],
        split_by_sample={"legacy-1": "train"},
        source_root=tmp_path,
    )
    assert record.source_id == "ProgramData/1/one.cpp"
    assert record.original_sample_id is None
    assert record.language == "CPP"
    assert record.source_path == "source/1/one.cpp"
    assert record.sha256 == hashlib.sha256(source_bytes).hexdigest()


def test_legacy_adapter_does_not_invent_variant_lineage(tmp_path):
    row = {
        "sample_id": "variant-1",
        "problem_id": "1",
        "language": "C",
        "source_path": "variant.c",
        "status": "success",
        "original_sample_id": "original-1",
    }

    with pytest.raises(CanonicalMetadataError, match="Missing source_id"):
        adapt_legacy_metadata_rows(
            [row],
            split_by_sample={"variant-1": "train"},
            source_root=tmp_path,
        )


def test_legacy_adapter_rejects_original_without_lineage_identity(tmp_path):
    row = {
        "sample_id": "legacy-original",
        "problem_id": "1",
        "language": "C",
        "source_path": "source/1/original.c",
        "status": "success",
    }

    with pytest.raises(CanonicalMetadataError, match="Missing source lineage"):
        adapt_legacy_metadata_rows(
            [row],
            split_by_sample={"legacy-original": "train"},
            source_root=tmp_path,
        )


def test_legacy_adapter_accepts_explicit_lineage_mapping(tmp_path):
    source_path = tmp_path / "source" / "1" / "original.c"
    source_path.parent.mkdir(parents=True)
    source_path.write_bytes(b"int main(void) { return 0; }\n")
    row = {
        "sample_id": "legacy-original",
        "problem_id": "1",
        "language": "C",
        "source_path": "source/1/original.c",
        "status": "success",
    }

    [record] = adapt_legacy_metadata_rows(
        [row],
        split_by_sample={"legacy-original": "train"},
        source_root=tmp_path,
        source_ids_by_sample={"legacy-original": "legacy-source-1"},
    )

    assert record.source_id == "legacy-source-1"


def test_variant_registry_adapter_inherits_explicit_parent_lineage(
    tmp_path,
):
    original = CanonicalSampleMetadata.from_mapping(original_row())
    variant_path = tmp_path / "variants" / "problem-1" / "sample-1_v001.cpp"
    variant_path.parent.mkdir(parents=True)
    variant_bytes = b"int main() { return 1; }\n"
    variant_path.write_bytes(variant_bytes)
    rows = [
        {
            "variant_id": "sample-1_v001",
            "original_sample_id": "sample-1",
            "problem_id": "problem-1",
            "split": "train",
            "validation_status": "PASS",
            "source_path": str(variant_path),
            "source_hash": hashlib.sha256(variant_bytes).hexdigest(),
        }
    ]

    [variant] = adapt_legacy_variant_registry_rows(
        rows,
        originals_by_id={"sample-1": original},
        source_root=tmp_path,
    )

    assert variant.source_id == original.source_id
    assert variant.source_id != variant.original_sample_id
    assert variant.original_sample_id == "sample-1"
    assert variant.sha256 == hashlib.sha256(variant_bytes).hexdigest()


def test_variant_registry_adapter_rejects_hash_mismatch(tmp_path):
    original = CanonicalSampleMetadata.from_mapping(original_row())
    variant_path = tmp_path / "variant.cpp"
    variant_path.write_bytes(b"actual variant content")
    row = {
        "variant_id": "sample-1_v001",
        "original_sample_id": "sample-1",
        "problem_id": "problem-1",
        "split": "train",
        "validation_status": "PASS",
        "source_path": str(variant_path),
        "source_hash": "0" * 64,
    }

    with pytest.raises(CanonicalMetadataError, match="SHA-256 mismatch"):
        adapt_legacy_variant_registry_rows(
            [row],
            originals_by_id={"sample-1": original},
            source_root=tmp_path,
        )
