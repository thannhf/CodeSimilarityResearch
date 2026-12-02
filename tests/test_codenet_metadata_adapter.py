import csv
import hashlib

import pytest

from src.data.codenet_metadata_adapter import (
    ManifestValidationError,
    run_adapter,
)


MANIFEST_FIELDS = [
    "sample_id",
    "problem_id",
    "submission_id",
    "language",
    "relative_path",
    "file_size_bytes",
    "sha256",
    "status",
]


def write_csv(path, fields, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def make_manifest_row(sample_id, problem_id, submission_id, path):
    return {
        "sample_id": sample_id,
        "problem_id": problem_id,
        "submission_id": submission_id,
        "language": "cpp",
        "relative_path": path,
        "file_size_bytes": "23",
        "sha256": hashlib.sha256(sample_id.encode()).hexdigest(),
        "status": "success",
    }


def test_adapter_writes_canonical_rows_from_explicit_legacy_splits(
    tmp_path,
):
    manifest_path = tmp_path / "manifest.csv"
    split_path = tmp_path / "source_splits.csv"
    output_dir = tmp_path / "output"
    rows = [
        make_manifest_row("sample-1", "problem-1", "submit-1", "cpp/1/a.cpp"),
        make_manifest_row("sample-2", "problem-2", "submit-2", "cpp/2/b.cpp"),
    ]
    write_csv(manifest_path, MANIFEST_FIELDS, rows)
    write_csv(
        split_path,
        ["sample_id", "split"],
        [
            {"sample_id": "sample-1", "split": "train"},
            {"sample_id": "sample-2", "split": "test"},
        ],
    )

    report = run_adapter(
        manifest_path=manifest_path,
        output_dir=output_dir,
        split_path=split_path,
    )

    with (output_dir / "samples.csv").open(
        encoding="utf-8",
        newline="",
    ) as file:
        sample_rows = list(csv.DictReader(file))
    with (output_dir / "source_splits.csv").open(
        encoding="utf-8",
        newline="",
    ) as file:
        split_rows = list(csv.DictReader(file))

    first = sample_rows[0]
    assert first["sample_id"] == "sample-1"
    assert first["problem_id"] == "problem-1"
    assert first["source_id"] == "submit-1"
    assert first["original_sample_id"] == ""
    assert first["language"] == "CPP"
    assert first["split"] == "train"
    assert first["source_path"] == "cpp/1/a.cpp"
    assert first["sha256"] == hashlib.sha256(b"sample-1").hexdigest()
    assert first["schema_version"] == "1.0.0"
    assert split_rows[1]["split"] == "test"
    assert report["samples"] == 2
    assert report["test_problems"] == 1


def test_adapter_rejects_missing_split_instead_of_assigning_one(tmp_path):
    manifest_path = tmp_path / "manifest.csv"
    output_dir = tmp_path / "output"
    write_csv(
        manifest_path,
        MANIFEST_FIELDS,
        [make_manifest_row("sample-1", "problem-1", "submit-1", "cpp/a.cpp")],
    )

    with pytest.raises(ManifestValidationError, match="explicit split"):
        run_adapter(
            manifest_path=manifest_path,
            output_dir=output_dir,
        )

    assert not output_dir.exists()


def test_adapter_rejects_invalid_manifest_sha256(tmp_path):
    manifest_path = tmp_path / "manifest.csv"
    write_csv(
        manifest_path,
        MANIFEST_FIELDS,
        [
            {
                **make_manifest_row(
                    "sample-1",
                    "problem-1",
                    "submit-1",
                    "cpp/a.cpp",
                ),
                "sha256": "not-a-digest",
            }
        ],
    )

    with pytest.raises(ManifestValidationError, match="sha256"):
        run_adapter(
            manifest_path=manifest_path,
            output_dir=tmp_path / "output",
            split_path=tmp_path / "missing-splits.csv",
        )
