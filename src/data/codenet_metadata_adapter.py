
from __future__ import annotations

import argparse
import csv
from pathlib import Path, PurePosixPath

from src.data.canonical_metadata import (
    CANONICAL_METADATA_FIELDS,
    CANONICAL_SCHEMA_VERSION,
    CanonicalMetadataError,
    CanonicalSampleMetadata,
    normalize_language,
    normalize_sha256,
    normalize_source_path,
    normalize_split,
    validate_metadata_collection,
)


VALID_LANGUAGES = {"C", "CPP"}
VALID_SPLITS = {"train", "validation", "test"}
SAMPLE_METADATA_FIELDS = [
    *CANONICAL_METADATA_FIELDS,
    "filename",
    "file_size_bytes",
]

MANIFEST_REQUIRED_COLUMNS = {
    "sample_id",
    "problem_id",
    "submission_id",
    "language",
    "relative_path",
    "file_size_bytes",
    "sha256",
    "status",
}


class CodeNetAdapterError(Exception):
    """Base error for CodeNet metadata adapter."""


class ManifestValidationError(CodeNetAdapterError):
    """Manifest is invalid or inconsistent."""


class OutputExistsError(CodeNetAdapterError):
    """Adapter output already exists and overwrite was not enabled."""


def read_manifest(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise ManifestValidationError(f"Manifest not found: {path}")

    try:
        with path.open(
            "r",
            encoding="utf-8-sig",
            newline="",
        ) as file:
            rows = list(csv.DictReader(file))
    except (OSError, UnicodeError, csv.Error) as exc:
        raise ManifestValidationError(
            f"Cannot read manifest: {path}"
        ) from exc

    if not rows:
        raise ManifestValidationError("Manifest contains no records.")

    actual_columns = set(rows[0].keys())
    missing_columns = MANIFEST_REQUIRED_COLUMNS - actual_columns

    if missing_columns:
        raise ManifestValidationError(
            f"Missing manifest columns: {sorted(missing_columns)}"
        )

    return rows


def validate_manifest(
    rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    seen_sample_ids: set[str] = set()
    validated: list[dict[str, str]] = []

    for row_number, row in enumerate(rows, start=2):
        sample_id = row["sample_id"].strip()
        problem_id = row["problem_id"].strip()
        submission_id = row["submission_id"].strip()
        try:
            language = normalize_language(row["language"])
            relative_path = normalize_source_path(row["relative_path"])
            sha256 = normalize_sha256(row["sha256"])
            status = row["status"].strip().lower()
        except (AttributeError, CanonicalMetadataError) as exc:
            raise ManifestValidationError(
                f"Invalid canonical metadata at CSV row {row_number}: {exc}"
            ) from exc

        if not sample_id or not problem_id or not submission_id:
            raise ManifestValidationError(
                f"Empty identifier at CSV row {row_number}."
            )

        if sample_id in seen_sample_ids:
            raise ManifestValidationError(
                f"Duplicate sample_id: {sample_id}"
            )
        seen_sample_ids.add(sample_id)

        if status != "success":
            raise ManifestValidationError(
                f"Unexpected status at row {row_number}: {status!r}"
            )

        source_path = PurePosixPath(relative_path)
        try:
            path_language = normalize_language(source_path.parts[0])
        except (IndexError, CanonicalMetadataError) as exc:
            raise ManifestValidationError(
                f"Language/path mismatch at row {row_number}: "
                f"{language} vs {relative_path}"
            ) from exc
        if path_language != language:
            raise ManifestValidationError(
                f"Language/path mismatch at row {row_number}: "
                f"{language} vs {relative_path}"
            )

        try:
            file_size = int(row["file_size_bytes"])
        except (TypeError, ValueError) as exc:
            raise ManifestValidationError(
                f"Invalid file size at row {row_number}."
            ) from exc

        if file_size < 0:
            raise ManifestValidationError(
                f"Negative file size at row {row_number}."
            )

        validated.append(
            {
                **row,
                "sample_id": sample_id,
                "problem_id": problem_id,
                "submission_id": submission_id,
                "language": language,
                "relative_path": relative_path,
                "file_size_bytes": str(file_size),
                "status": status,
                "sha256": sha256,
            }
        )

    return validated


def build_output_rows(
    manifest_rows: list[dict[str, str]],
    split_by_sample: dict[str, str],
) -> tuple[
    list[dict[str, str]],
    list[dict[str, str]],
    list[dict[str, str]],
]:
    samples: list[dict[str, str]] = []
    source_splits: list[dict[str, str]] = []
    records: list[CanonicalSampleMetadata] = []

    for row in manifest_rows:
        sample_id = row["sample_id"]
        problem_id = row["problem_id"]
        split = split_by_sample[sample_id]
        try:
            record = CanonicalSampleMetadata.from_mapping(
                {
                    "sample_id": sample_id,
                    "problem_id": problem_id,
                    "source_id": row["submission_id"],
                    "original_sample_id": None,
                    "language": row["language"],
                    "split": split,
                    "source_path": row["relative_path"],
                    "status": row["status"],
                    "sha256": row["sha256"],
                    "schema_version": CANONICAL_SCHEMA_VERSION,
                }
            )
        except CanonicalMetadataError as exc:
            raise ManifestValidationError(str(exc)) from exc
        records.append(record)
        samples.append(
            {
                **record.to_row(),
                "filename": PurePosixPath(record.source_path).name,
                "file_size_bytes": row["file_size_bytes"],
            }
        )

        source_splits.append(
            {
                "sample_id": sample_id,
                "split": split,
            }
        )

    try:
        validate_metadata_collection(records)
    except CanonicalMetadataError as exc:
        raise ManifestValidationError(str(exc)) from exc

    samples.sort(key=lambda row: row["sample_id"])
    source_splits.sort(key=lambda row: row["sample_id"])

    problem_splits: dict[str, str] = {}
    for row in samples:
        problem_id = row["problem_id"]
        split = row["split"]
        previous_split = problem_splits.setdefault(problem_id, split)
        if previous_split != split:
            raise ManifestValidationError(
                f"Problem {problem_id!r} has samples assigned to "
                "different splits."
            )
    problem_split_rows = [
        {"problem_id": problem_id, "split": split, "seed": ""}
        for problem_id, split in sorted(problem_splits.items())
    ]

    return samples, source_splits, problem_split_rows


def read_split_assignments(
    path: Path,
    manifest_rows: list[dict[str, str]],
) -> dict[str, str]:
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            rows = list(csv.DictReader(file))
    except (OSError, UnicodeError, csv.Error) as exc:
        raise ManifestValidationError(
            f"Cannot read split assignments: {path}"
        ) from exc
    if not rows:
        raise ManifestValidationError("Split assignments contain no records.")

    columns = set(rows[0])
    key_field = (
        "sample_id"
        if "sample_id" in columns
        else "problem_id"
        if "problem_id" in columns
        else None
    )
    if key_field is None or "split" not in columns:
        raise ManifestValidationError(
            "Split file must contain sample_id or problem_id and split."
        )

    assignments: dict[str, str] = {}
    for row_number, row in enumerate(rows, start=2):
        key = row.get(key_field, "").strip()
        if not key:
            raise ManifestValidationError(
                f"Empty {key_field} in split CSV row {row_number}."
            )
        if key in assignments:
            raise ManifestValidationError(
                f"Duplicate {key_field} in split file: {key}."
            )
        try:
            assignments[key] = normalize_split(row.get("split"))
        except CanonicalMetadataError as exc:
            raise ManifestValidationError(str(exc)) from exc

    input_ids = (
        {row["sample_id"] for row in manifest_rows}
        if key_field == "sample_id"
        else {row["problem_id"] for row in manifest_rows}
    )
    if set(assignments) != input_ids:
        raise ManifestValidationError(
            f"Split assignments do not match manifest {key_field}s."
        )

    if key_field == "problem_id":
        return {
            row["sample_id"]: assignments[row["problem_id"]]
            for row in manifest_rows
        }
    return assignments


def write_csv(
    path: Path,
    rows: list[dict[str, str]],
    fieldnames: list[str],
    overwrite: bool = False,
) -> None:
    if path.exists() and not overwrite:
        raise OutputExistsError(
            f"Output already exists (use --overwrite to replace): {path}"
        )

    path.parent.mkdir(parents=True, exist_ok=True)

    try:
        with path.open(
            "w",
            encoding="utf-8",
            newline="",
        ) as file:
            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames,
                extrasaction="raise",
            )
            writer.writeheader()
            writer.writerows(rows)
    except (OSError, csv.Error) as exc:
        raise CodeNetAdapterError(
            f"Cannot write CSV: {path}"
        ) from exc


def run_adapter(
    manifest_path: Path,
    output_dir: Path,
    split_path: Path | None = None,
    overwrite: bool = False,
) -> dict[str, int]:
    manifest_rows = validate_manifest(
        read_manifest(manifest_path)
    )

    embedded_splits: dict[str, str] = {}
    for row in manifest_rows:
        if (row.get("split") or "").strip():
            try:
                embedded_splits[row["sample_id"]] = normalize_split(
                    row["split"]
                )
            except CanonicalMetadataError as exc:
                raise ManifestValidationError(str(exc)) from exc

    if split_path is not None:
        split_assignments = read_split_assignments(
            split_path,
            manifest_rows,
        )
        if embedded_splits and embedded_splits != split_assignments:
            raise ManifestValidationError(
                "Manifest split values conflict with the split file."
            )
    elif len(embedded_splits) == len(manifest_rows):
        split_assignments = embedded_splits
    else:
        raise ManifestValidationError(
            "No complete explicit split assignment was provided; "
            "supply a split column or --splits."
        )

    samples, source_splits, problem_split_rows = (
        build_output_rows(
            manifest_rows,
            split_assignments,
        )
    )

    samples_path = output_dir / "samples.csv"
    source_splits_path = output_dir / "source_splits.csv"
    problem_splits_path = output_dir / "problem_splits.csv"

    output_paths = [
        samples_path,
        source_splits_path,
        problem_splits_path,
    ]

    if not overwrite:
        existing = [path for path in output_paths if path.exists()]
        if existing:
            raise OutputExistsError(
                "Refusing to overwrite existing output(s): "
                + ", ".join(str(path) for path in existing)
            )

    write_csv(
        samples_path,
        samples,
        SAMPLE_METADATA_FIELDS,
        overwrite=overwrite,
    )

    write_csv(
        source_splits_path,
        source_splits,
        ["sample_id", "split"],
        overwrite=overwrite,
    )

    write_csv(
        problem_splits_path,
        problem_split_rows,
        ["problem_id", "split", "seed"],
        overwrite=overwrite,
    )

    return {
        "samples": len(samples),
        "problems": len(
            {row["problem_id"] for row in manifest_rows}
        ),
        "train_problems": sum(
            row["split"] == "train" for row in problem_split_rows
        ),
        "validation_problems": sum(
            row["split"] == "validation" for row in problem_split_rows
        ),
        "test_problems": sum(
            row["split"] == "test" for row in problem_split_rows
        ),
        "C_samples": sum(
            row["language"] == "C"
            for row in samples
        ),
        "CPP_samples": sum(
            row["language"] == "CPP"
            for row in samples
        ),
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Convert the CodeNet pilot extraction manifest "
            "into metadata compatible with VariantSourceLoader."
        )
    )

    parser.add_argument(
        "--manifest",
        type=Path,
        default=Path(
            "data/processed/codenet_pilot/"
            "extraction_manifest.csv"
        ),
    )

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path(
            "data/processed/codenet_pilot/metadata"
        ),
    )

    parser.add_argument(
        "--splits",
        type=Path,
        help=(
            "Existing sample_id/split or problem_id/split CSV. "
            "Splits are never assigned by this adapter."
        ),
    )

    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing output CSV files.",
    )

    args = parser.parse_args()

    summary = run_adapter(
        manifest_path=args.manifest,
        output_dir=args.output_dir,
        split_path=args.splits,
        overwrite=args.overwrite,
    )

    print("CodeNet metadata adapter: PASS")
    for key, value in summary.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
