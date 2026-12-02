import csv

import pytest

from scripts.generate_source_splits import load_samples


def write_samples(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=(
                "sample_id",
                "problem_id",
                "source_path",
                "status",
                "language",
            ),
        )
        writer.writeheader()
        writer.writerows(rows)


def test_source_split_input_uses_configured_language(tmp_path):
    metadata_path = tmp_path / "samples.csv"
    write_samples(
        metadata_path,
        [
            {
                "sample_id": "c1",
                "problem_id": "1",
                "source_path": "c1.c",
                "status": "success",
                "language": "C",
            },
            {
                "sample_id": "cpp1",
                "problem_id": "2",
                "source_path": "cpp1.cpp",
                "status": "success",
                "language": "CXX",
            },
        ],
    )

    samples = load_samples(metadata_path, "CPP")

    assert [sample["sample_id"] for sample in samples] == ["cpp1"]
    assert samples[0]["language"] == "CPP"


def test_source_split_input_rejects_invalid_language_metadata(tmp_path):
    metadata_path = tmp_path / "samples.csv"
    write_samples(
        metadata_path,
        [
            {
                "sample_id": "bad",
                "problem_id": "1",
                "source_path": "bad.cpp",
                "status": "success",
                "language": "Rust",
            },
        ],
    )

    with pytest.raises(RuntimeError, match="Invalid language"):
        load_samples(metadata_path, "CPP")
