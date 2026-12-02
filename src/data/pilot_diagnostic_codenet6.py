
from __future__ import annotations

import hashlib
import random
import shutil
import subprocess
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from src.transformations import (
    WhitespaceTransformation,
    FormattingTransformation,
    CommentsTransformation,
)
from src.transformations.validation.models import ValidationStatus
from src.transformations.validation.v1_structural import StructuralValidator
from src.transformations.validation.v2_transformation import TransformationValidator

ROOT = Path(__file__).resolve().parents[2]
PILOT_ROOT = ROOT / "data" / "processed" / "codenet_variant_pilot6"

SAMPLES_CSV = PILOT_ROOT / "metadata" / "samples.csv"
SPLITS_CSV = PILOT_ROOT / "metadata" / "source_splits.csv"

TARGET_VARIANTS = 2
MAX_ATTEMPTS = 5
MASTER_SEED = 42
TIMEOUT = 10

TRANSFORMATIONS = [
    WhitespaceTransformation(),
    FormattingTransformation(),
    CommentsTransformation(),
]

V1 = StructuralValidator()
V2 = TransformationValidator()


def stable_seed(*parts):
    payload = "|".join(str(p) for p in parts).encode("utf-8")
    return int.from_bytes(
        hashlib.sha256(payload).digest()[:8],
        byteorder="big",
        signed=False,
    )


def load_samples():
    import csv

    with SAMPLES_CSV.open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        samples = list(csv.DictReader(f))

    with SPLITS_CSV.open(
        "r", encoding="utf-8-sig", newline=""
    ) as f:
        splits = list(csv.DictReader(f))

    split_map = {
        row["sample_id"]: row["split"]
        for row in splits
    }

    selected = [
        row for row in samples
        if row.get("status") == "success"
        and row.get("language") in {"C", "CPP"}
        and split_map.get(row["sample_id"]) == "train"
    ]

    selected.sort(key=lambda r: r["sample_id"])
    return selected


def compile_candidate(candidate, language):
    compiler, standard, mode, suffix = {
        "C": ("gcc", "c17", "c", ".c"),
        "CPP": ("g++", "c++17", "c++", ".cpp"),
    }[language]

    compiler_path = shutil.which(compiler)
    if not compiler_path:
        return "ERROR", "COMPILER_UNAVAILABLE"

    try:
        with tempfile.TemporaryDirectory(
            prefix="pilot6_diagnostic_"
        ) as tmp:
            path = Path(tmp) / f"candidate{suffix}"
            path.write_text(
                candidate, encoding="utf-8", newline=""
            )

            result = subprocess.run(
                [
                    compiler_path,
                    f"-std={standard}",
                    "-fsyntax-only",
                    "-x",
                    mode,
                    str(path),
                ],
                capture_output=True,
                text=True,
                timeout=TIMEOUT,
                check=False,
            )

            return (
                ("PASS", None)
                if result.returncode == 0
                else ("FAIL", "SYNTAX_ERROR")
            )

    except subprocess.TimeoutExpired:
        return "ERROR", "VALIDATION_TIMEOUT"
    except OSError:
        return "ERROR", "COMPILER_EXECUTION_ERROR"


def validate(original, candidate, sample_id, transformation, seed, language):
    v1 = V1.validate(
        original=original,
        candidate=candidate,
        variant_id=f"{sample_id}_diagnostic",
        original_sample_id=sample_id,
        transformation_type=transformation.name,
    )

    try:
        v2 = V2.validate(
            original=original,
            candidate=candidate,
            transformation=transformation,
            seed=seed,
        )
    except Exception:
        return "ERROR", "V2_EXCEPTION"

    v3_status, v3_reason = compile_candidate(candidate, language)

    if (
        v1.status == ValidationStatus.PASS
        and v2.status == ValidationStatus.PASS
        and v3_status == "PASS"
    ):
        return "PASS", None

    if (
        v1.status == ValidationStatus.ERROR
        or v2.status == ValidationStatus.ERROR
        or v3_status == "ERROR"
    ):
        return "ERROR", (
            f"V1={v1.status.value};"
            f"V2={v2.status.value};"
            f"V3={v3_reason}"
        )

    return "FAIL", (
        f"V1={v1.status.value};"
        f"V2={v2.status.value};"
        f"V3={v3_reason}"
    )


def main():
    samples = load_samples()

    if len(samples) != 6:
        raise SystemExit(f"Expected 6 samples, got {len(samples)}")

    transformation_stats = defaultdict(Counter)
    sample_stats = defaultdict(Counter)
    total = Counter()

    for sample in samples:
        sample_id = sample["sample_id"]
        language = sample["language"]
        original = (
            PILOT_ROOT / sample["source_path"]
        ).read_text(encoding="utf-8")

        sample_seed = stable_seed(MASTER_SEED, sample_id)
        order = list(TRANSFORMATIONS)
        random.Random(sample_seed).shuffle(order)

        accepted_count = 0

        for variant_index in range(1, TARGET_VARIANTS + 1):
            accepted = False

            for attempt_index in range(1, MAX_ATTEMPTS + 1):
                transformation = order[
                    (variant_index + attempt_index - 2)
                    % len(order)
                ]
                name = transformation.name

                seed = stable_seed(
                    MASTER_SEED,
                    sample_id,
                    variant_index,
                    attempt_index,
                    name,
                )

                stats = transformation_stats[name]
                sample_counter = sample_stats[sample_id]

                stats["attempts"] += 1
                sample_counter["attempts"] += 1
                total["attempts"] += 1

                try:
                    result = transformation.transform(
                        original, seed=seed
                    )
                except Exception as exc:
                    reason = f"TRANSFORMATION_ERROR:{type(exc).__name__}"
                    stats[reason] += 1
                    sample_counter[reason] += 1
                    total[reason] += 1
                    continue

                candidate = result.transformed_text

                if not result.changed:
                    stats["NO_CHANGE"] += 1
                    sample_counter["NO_CHANGE"] += 1
                    total["NO_CHANGE"] += 1
                    continue

                if candidate == original:
                    stats["SOURCE_IDENTICAL"] += 1
                    sample_counter["SOURCE_IDENTICAL"] += 1
                    total["SOURCE_IDENTICAL"] += 1
                    continue

                stats["changed"] += 1
                sample_counter["changed"] += 1
                total["changed"] += 1

                validation_status, reason = validate(
                    original,
                    candidate,
                    sample_id,
                    transformation,
                    seed,
                    language,
                )

                stats[f"validation_{validation_status}"] += 1
                sample_counter[f"validation_{validation_status}"] += 1
                total[f"validation_{validation_status}"] += 1

                if validation_status != "PASS":
                    stats[f"validation_rejection:{reason}"] += 1
                    sample_counter[f"validation_rejection:{reason}"] += 1
                    total[f"validation_rejection:{reason}"] += 1
                    continue

                stats["accepted"] += 1
                sample_counter["accepted"] += 1
                total["accepted"] += 1

                accepted_count += 1
                accepted = True
                break

            if not accepted:
                continue

        sample_stats[sample_id]["accepted_variants"] = accepted_count

    print("\n========== DIAGNOSTIC SUMMARY ==========")
    print("Samples:", len(samples))
    print("Seed:", MASTER_SEED)
    print("Total attempts:", total["attempts"])
    print("Total accepted:", total["accepted"])

    print("\n--- BY TRANSFORMATION ---")
    for transformation in TRANSFORMATIONS:
        name = transformation.name
        stats = transformation_stats[name]

        print(f"\n[{name}]")
        for key, value in sorted(stats.items()):
            print(f"  {key}: {value}")

    print("\n--- BY SAMPLE ---")
    for sample_id, stats in sorted(sample_stats.items()):
        print(f"\n[{sample_id}]")
        for key, value in sorted(stats.items()):
            print(f"  {key}: {value}")

    print("\n--- TOTAL REJECTIONS ---")
    for key, value in sorted(total.items()):
        if key not in {"attempts", "accepted", "changed"}:
            print(f"  {key}: {value}")

    print("\nDIAGNOSTIC COMPLETE — NO ARTIFACTS WRITTEN.")


if __name__ == "__main__":
    main()
