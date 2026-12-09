from __future__ import annotations

import argparse
import csv
import hashlib
import json
import random
import shutil
import subprocess
import tempfile
import time
from collections import Counter
from pathlib import Path

from src.transformations import (
    CommentsTransformation,
    FormattingTransformation,
    WhitespaceTransformation,
)
from src.transformations.validation.models import ValidationStatus
from src.transformations.validation.v1_structural import StructuralValidator
from src.transformations.validation.v2_transformation import TransformationValidator
from src.transformations.validation.v3_syntax import SyntaxValidator


ROOT = Path(__file__).resolve().parents[2]

SOURCE_ROOT = ROOT / "data" / "processed" / "codenet_pilot"
OUTPUT_ROOT = ROOT / "data" / "processed" / "codenet_variant_expansion" / "batch1"
MANIFEST_PATH = OUTPUT_ROOT / "selection_manifest.csv"

VARIANTS_ROOT = OUTPUT_ROOT / "variants"
REGISTRY_PATH = OUTPUT_ROOT / "metadata" / "variant_registry.csv"
REPORT_PATH = OUTPUT_ROOT / "reports" / "variant_generation_report.json"
ATTEMPTS_PATH = OUTPUT_ROOT / "reports" / "variant_attempts.csv"

TARGET_VARIANTS = 2
MAX_ATTEMPTS_PER_VARIANT = 5
MASTER_SEED = 42
TIMEOUT_SECONDS = 10

EXPECTED_SAMPLES = 12
EXPECTED_LANGUAGE_COUNTS = Counter({"C": 6, "CPP": 6})
PILOT_IDS = {
    "codenet_s000107430",
    "codenet_s000473771",
    "codenet_s000703611",
    "codenet_s000105152",
    "codenet_s000354939",
    "codenet_s000407728",
}

TRANSFORMATIONS = [
    WhitespaceTransformation(),
    FormattingTransformation(),
    CommentsTransformation(),
]

V1 = StructuralValidator()
V2 = TransformationValidator()
V3 = SyntaxValidator()


def stable_seed(*parts: object) -> int:
    payload = "|".join(str(part) for part in parts).encode("utf-8")
    return int.from_bytes(
        hashlib.sha256(payload).digest()[:8],
        byteorder="big",
        signed=False,
    )


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_integrated_metadata() -> tuple[dict[str, dict], dict[str, str]]:
    metadata_root = SOURCE_ROOT / "metadata"
    samples_path = metadata_root / "samples.csv"
    splits_path = metadata_root / "source_splits.csv"

    for path in (samples_path, splits_path):
        if not path.is_file():
            raise SystemExit(f"Integrated metadata file missing: {path}")

    with samples_path.open("r", encoding="utf-8-sig", newline="") as handle:
        sample_rows = list(csv.DictReader(handle))
    with splits_path.open("r", encoding="utf-8-sig", newline="") as handle:
        split_rows = list(csv.DictReader(handle))

    sample_ids = [row.get("sample_id", "") for row in sample_rows]
    split_ids = [row.get("sample_id", "") for row in split_rows]
    if len(sample_ids) != len(set(sample_ids)):
        raise SystemExit("Duplicate sample_id in integrated samples.csv.")
    if len(split_ids) != len(set(split_ids)):
        raise SystemExit("Duplicate sample_id in integrated source_splits.csv.")

    samples_by_id = {row["sample_id"]: row for row in sample_rows}
    splits_by_id = {row["sample_id"]: row["split"] for row in split_rows}
    return samples_by_id, splits_by_id


def load_manifest() -> list[dict]:
    with MANIFEST_PATH.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))

    required_columns = {
        "sample_id", "problem_id", "language", "source_path",
        "split", "selection_seed", "batch",
    }
    if not rows:
        raise SystemExit("Selection manifest is empty.")

    if set(rows[0].keys()) != required_columns:
        raise SystemExit(
            f"Manifest schema mismatch: {list(rows[0].keys())}"
        )

    if len(rows) != EXPECTED_SAMPLES:
        raise SystemExit(
            f"Expected {EXPECTED_SAMPLES} manifest rows, found {len(rows)}."
        )

    sample_ids = [row["sample_id"] for row in rows]
    problem_ids = [row["problem_id"] for row in rows]

    if len(set(sample_ids)) != len(sample_ids):
        raise SystemExit("Duplicate sample_id in manifest.")

    if len(set(problem_ids)) != EXPECTED_SAMPLES:
        raise SystemExit("Manifest must contain 12 unique problem_ids.")

    language_counts = Counter(row["language"] for row in rows)
    if language_counts != EXPECTED_LANGUAGE_COUNTS:
        raise SystemExit(
            f"Expected C6/CPP6; found {dict(language_counts)}."
        )

    for row in rows:
        if row["split"] != "train":
            raise SystemExit(
                f"Non-train sample in manifest: {row['sample_id']}"
            )
        if row["selection_seed"] != str(MASTER_SEED):
            raise SystemExit(
                f"Unexpected selection seed: {row['sample_id']}"
            )
        if row["batch"] != "batch1":
            raise SystemExit(
                f"Unexpected batch label: {row['sample_id']}"
            )
        if row["sample_id"] in PILOT_IDS:
            raise SystemExit(
                f"Pilot sample overlap: {row['sample_id']}"
            )

        expected_ext = ".c" if row["language"] == "C" else ".cpp"
        if not row["source_path"].endswith(expected_ext):
            raise SystemExit(
                f"Source extension/language mismatch: {row['sample_id']}"
            )

        source_path = SOURCE_ROOT / row["source_path"]
        if not source_path.is_file():
            raise SystemExit(f"Missing source file: {source_path}")

    integrated_samples, integrated_splits = load_integrated_metadata()
    for row in rows:
        sample_id = row["sample_id"]
        metadata_row = integrated_samples.get(sample_id)
        if metadata_row is None:
            raise SystemExit(
                f"Sample absent from integrated samples.csv: {sample_id}"
            )

        for field in ("problem_id", "language", "source_path"):
            if metadata_row.get(field) != row[field]:
                raise SystemExit(
                    f"Manifest/integrated metadata mismatch for {sample_id} "
                    f"field {field}: {row[field]!r} != {metadata_row.get(field)!r}"
                )

        if metadata_row.get("status") != "success":
            raise SystemExit(
                f"Integrated sample status is not success: {sample_id} "
                f"({metadata_row.get('status')!r})"
            )

        if integrated_splits.get(sample_id) != "train":
            raise SystemExit(
                f"Integrated split is not train for manifest sample: {sample_id} "
                f"({integrated_splits.get(sample_id)!r})"
            )

    rows.sort(key=lambda row: row["sample_id"])
    return rows


def compile_syntax(candidate: str, language: str) -> dict:
    if language == "C":
        compiler = "gcc"
        standard = "c17"
        mode = "c"
        suffix = ".c"
    elif language == "CPP":
        compiler = "g++"
        standard = "c++17"
        mode = "c++"
        suffix = ".cpp"
    else:
        return {
            "status": "ERROR",
            "reason": "UNSUPPORTED_LANGUAGE",
            "details": {"language": language},
        }

    compiler_path = shutil.which(compiler)
    if compiler_path is None:
        return {
            "status": "ERROR",
            "reason": "COMPILER_UNAVAILABLE",
            "details": {"compiler": compiler},
        }

    try:
        with tempfile.TemporaryDirectory(prefix="codenet_expansion_batch1_") as temp_dir:
            source_path = Path(temp_dir) / f"candidate{suffix}"
            source_path.write_text(
                candidate, encoding="utf-8", newline=""
            )

            command = [
                compiler_path,
                f"-std={standard}",
                "-fsyntax-only",
                "-x",
                mode,
                str(source_path),
            ]

            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=TIMEOUT_SECONDS,
                check=False,
            )

            if completed.returncode == 0:
                return {
                    "status": "PASS",
                    "reason": None,
                    "details": {
                        "compiler": compiler,
                        "standard": standard,
                        "return_code": 0,
                    },
                }

            return {
                "status": "FAIL",
                "reason": "SYNTAX_ERROR",
                "details": {
                    "compiler": compiler,
                    "standard": standard,
                    "return_code": completed.returncode,
                    "stderr": completed.stderr[-4000:],
                },
            }

    except subprocess.TimeoutExpired:
        return {
            "status": "ERROR",
            "reason": "VALIDATION_TIMEOUT",
            "details": {"timeout_seconds": TIMEOUT_SECONDS},
        }
    except OSError as exc:
        return {
            "status": "ERROR",
            "reason": "COMPILER_EXECUTION_ERROR",
            "details": {"exception_type": type(exc).__name__},
        }


def validation_status(result) -> str:
    return result.status.value


def validate_candidate(
    sample_id: str,
    original: str,
    candidate: str,
    transformation,
    transformation_name: str,
    seed: int,
    language: str,
) -> dict:
    variant_id = f"{sample_id}_validation"

    v1 = V1.validate(
        original=original,
        candidate=candidate,
        variant_id=variant_id,
        original_sample_id=sample_id,
        transformation_type=transformation_name,
    )

    try:
        v2 = V2.validate(
            original=original,
            candidate=candidate,
            transformation=transformation,
            seed=seed,
        )
    except Exception as exc:
        from src.transformations.validation.models import ValidationResult

        v2 = ValidationResult(
            validator_name="V2_TRANSFORMATION",
            status=ValidationStatus.ERROR,
            reason_codes=("V2_EXCEPTION",),
            message="V2 replay raised an exception.",
            details={"exception_type": type(exc).__name__},
        )

    v3_data = compile_syntax(candidate, language)

    all_pass = (
        v1.status == ValidationStatus.PASS
        and v2.status == ValidationStatus.PASS
        and v3_data["status"] == "PASS"
    )

    has_error = (
        v1.status == ValidationStatus.ERROR
        or v2.status == ValidationStatus.ERROR
        or v3_data["status"] == "ERROR"
    )

    if all_pass:
        overall = "PASS"
    elif has_error:
        overall = "ERROR"
    else:
        overall = "FAIL"

    return {
        "overall": overall,
        "v1": {
            "status": validation_status(v1),
            "reasons": list(v1.reason_codes),
            "message": v1.message,
        },
        "v2": {
            "status": validation_status(v2),
            "reasons": list(v2.reason_codes),
            "message": v2.message,
            "details": v2.details,
        },
        "v3": v3_data,
    }


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Isolated CodeNet Expansion Batch 1 variant generator."
    )
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--seed", type=int, default=MASTER_SEED)
    args = parser.parse_args()

    if not MANIFEST_PATH.is_file():
        raise SystemExit(f"Selection manifest not found: {MANIFEST_PATH}")

    samples = load_manifest()
    language_counts = Counter(row["language"] for row in samples)

    if not args.dry_run:
        for path in (REGISTRY_PATH, REPORT_PATH, ATTEMPTS_PATH):
            if path.exists():
                raise SystemExit(
                    f"Refusing to overwrite existing artifact: {path}"
                )

        if VARIANTS_ROOT.exists() and any(VARIANTS_ROOT.rglob("*")):
            raise SystemExit(
                f"Variants directory is not empty; refusing overwrite: "
                f"{VARIANTS_ROOT}"
            )

    print("Expansion Batch 1 samples:", len(samples))
    print("Language counts:", dict(language_counts))
    print("Unique problems:", len({row["problem_id"] for row in samples}))
    print("Seed:", args.seed)
    print("Dry run:", args.dry_run)

    attempts_log = []
    accepted_records = []
    sample_reports = []
    start_time = time.perf_counter()

    for sample in samples:
        sample_id = sample["sample_id"]
        language = sample["language"]
        source_path = SOURCE_ROOT / sample["source_path"]

        original = source_path.read_text(encoding="utf-8")
        sample_seed = stable_seed(args.seed, sample_id)

        transformation_order = list(TRANSFORMATIONS)
        random.Random(sample_seed).shuffle(transformation_order)

        accepted_for_sample = 0
        attempt_count = 0
        accepted_transformations = set()
        accepted_hashes = set()

        for variant_index in range(1, TARGET_VARIANTS + 1):
            variant_accepted = False
            attempted_transformations = set()

            for attempt_index in range(1, MAX_ATTEMPTS_PER_VARIANT + 1):
                attempt_count += 1

                preferred = [
                    item for item in transformation_order
                    if item.name not in accepted_transformations
                ]
                untried = [
                    item for item in preferred
                    if item.name not in attempted_transformations
                ]

                if untried:
                    transformation = untried[0]
                elif preferred:
                    transformation = preferred[
                        (attempt_index - 1) % len(preferred)
                    ]
                else:
                    transformation = transformation_order[
                        (attempt_index - 1) % len(transformation_order)
                    ]

                attempted_transformations.add(transformation.name)
                transformation_name = transformation.name

                attempt_seed = stable_seed(
                    args.seed,
                    sample_id,
                    variant_index,
                    attempt_index,
                    transformation_name,
                )

                record = {
                    "sample_id": sample_id,
                    "language": language,
                    "variant_index": variant_index,
                    "attempt_index": attempt_index,
                    "transformation": transformation_name,
                    "seed": attempt_seed,
                    "accepted": False,
                    "rejection_reason": None,
                    "original_sha256": sha256_text(original),
                    "candidate_sha256": None,
                    "v1_status": None,
                    "v2_status": None,
                    "v3_status": None,
                    "v3_reason": None,
                    "compiler_details": {},
                    "variant_id": None,
                    "variant_path": None,
                }

                try:
                    transform_result = transformation.transform(
                        original, seed=attempt_seed
                    )
                except Exception as exc:
                    record["rejection_reason"] = (
                        f"TRANSFORMATION_ERROR:{type(exc).__name__}"
                    )
                    attempts_log.append(record)
                    continue

                candidate = transform_result.transformed_text
                record["candidate_sha256"] = sha256_text(candidate)

                if not transform_result.changed:
                    record["rejection_reason"] = "NO_CHANGE"
                    attempts_log.append(record)
                    continue

                if candidate == original:
                    record["rejection_reason"] = "SOURCE_IDENTICAL"
                    attempts_log.append(record)
                    continue

                if record["candidate_sha256"] in accepted_hashes:
                    record["rejection_reason"] = "DUPLICATE_CONTENT"
                    attempts_log.append(record)
                    continue

                validation = validate_candidate(
                    sample_id=sample_id,
                    original=original,
                    candidate=candidate,
                    transformation=transformation,
                    transformation_name=transformation_name,
                    seed=attempt_seed,
                    language=language,
                )

                record["v1_status"] = validation["v1"]["status"]
                record["v2_status"] = validation["v2"]["status"]
                record["v3_status"] = validation["v3"]["status"]
                record["v3_reason"] = validation["v3"]["reason"]
                record["compiler_details"] = validation["v3"]["details"]

                if validation["overall"] != "PASS":
                    record["rejection_reason"] = (
                        f"VALIDATION_{validation['overall']}:"
                        f"V1={record['v1_status']};"
                        f"V2={record['v2_status']};"
                        f"V3={record['v3_status']};"
                        f"V3_REASON={record['v3_reason']}"
                    )
                    attempts_log.append(record)
                    continue

                variant_id = f"{sample_id}_v{variant_index:03d}"
                extension = ".c" if language == "C" else ".cpp"
                relative_variant_path = (
                    Path("variants")
                    / language
                    / sample["problem_id"]
                    / f"{variant_id}{extension}"
                )

                record["accepted"] = True
                record["variant_id"] = variant_id
                record["variant_path"] = relative_variant_path.as_posix()
                record["rejection_reason"] = None

                accepted_records.append({
                    "variant_id": variant_id,
                    "original_sample_id": sample_id,
                    "problem_id": sample["problem_id"],
                    "language": language,
                    "transformation": transformation_name,
                    "seed": attempt_seed,
                    "source_sha256": sha256_text(original),
                    "variant_sha256": sha256_text(candidate),
                    "relative_path": relative_variant_path.as_posix(),
                    "source_text": original,
                    "variant_text": candidate,
                })

                attempts_log.append(record)
                accepted_for_sample += 1
                accepted_transformations.add(transformation_name)
                accepted_hashes.add(record["candidate_sha256"])
                variant_accepted = True
                break

            if not variant_accepted:
                continue

        sample_reports.append({
            "sample_id": sample_id,
            "problem_id": sample["problem_id"],
            "language": language,
            "seed": sample_seed,
            "target_variants": TARGET_VARIANTS,
            "accepted_variants": accepted_for_sample,
            "attempts": attempt_count,
            "status": (
                "COMPLETED"
                if accepted_for_sample == TARGET_VARIANTS
                else "PARTIAL"
                if accepted_for_sample > 0
                else "FAILED"
            ),
        })

    elapsed_seconds = time.perf_counter() - start_time
    rejection_counts = Counter(
        row["rejection_reason"]
        for row in attempts_log
        if not row["accepted"]
    )

    summary = {
        "experiment": "CodeNet Variant Generation Expansion Batch 1",
        "master_seed": args.seed,
        "dry_run": args.dry_run,
        "target_variants_per_sample": TARGET_VARIANTS,
        "max_attempts_per_variant": MAX_ATTEMPTS_PER_VARIANT,
        "samples_total": len(samples),
        "language_counts": dict(language_counts),
        "variants_target": len(samples) * TARGET_VARIANTS,
        "variants_accepted": len(accepted_records),
        "attempts_total": len(attempts_log),
        "rejections": dict(rejection_counts),
        "acceptance_rate": (
            len(accepted_records) / len(attempts_log)
            if attempts_log else 0.0
        ),
        "elapsed_seconds": elapsed_seconds,
        "sample_results": sample_reports,
    }

    print(json.dumps(summary, indent=2, ensure_ascii=False))

    if args.dry_run:
        print("\nDRY RUN: no variant files or reports written.")
        return 0

    registry_rows = []
    for record in accepted_records:
        output_path = OUTPUT_ROOT / record["relative_path"]
        if output_path.exists():
            raise SystemExit(
                f"Refusing to overwrite variant file: {output_path}"
            )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            record["variant_text"],
            encoding="utf-8",
            newline="",
        )

        registry_rows.append({
            key: record[key]
            for key in (
                "variant_id",
                "original_sample_id",
                "problem_id",
                "language",
                "transformation",
                "seed",
                "source_sha256",
                "variant_sha256",
                "relative_path",
            )
        })

    write_csv(
        REGISTRY_PATH,
        registry_rows,
        [
            "variant_id",
            "original_sample_id",
            "problem_id",
            "language",
            "transformation",
            "seed",
            "source_sha256",
            "variant_sha256",
            "relative_path",
        ],
    )

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    write_csv(
        ATTEMPTS_PATH,
        [
            {
                **row,
                "compiler_details": json.dumps(
                    row["compiler_details"], ensure_ascii=False
                ),
            }
            for row in attempts_log
        ],
        [
            "sample_id",
            "language",
            "variant_index",
            "attempt_index",
            "transformation",
            "seed",
            "accepted",
            "rejection_reason",
            "original_sha256",
            "candidate_sha256",
            "v1_status",
            "v2_status",
            "v3_status",
            "v3_reason",
            "compiler_details",
            "variant_id",
            "variant_path",
        ],
    )

    print("\nArtifacts written:")
    print("Registry :", REGISTRY_PATH)
    print("Report  :", REPORT_PATH)
    print("Attempts:", ATTEMPTS_PATH)
    print("Variants:", VARIANTS_ROOT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
