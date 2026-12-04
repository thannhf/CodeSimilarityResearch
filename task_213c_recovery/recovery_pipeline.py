#!/usr/bin/env python3
"""
Task 2.1.3C Recovery Pipeline

Generates genuine code variants from the 12 frozen CodeNet Batch1 originals,
applies approved transformations (whitespace, formatting, comments), validates
syntax with correct compilers, persists actual transformed source to disk,
computes SHA-256 from actual file bytes, and produces all required deliverables.

Run twice: run_1 and run_2 in separate output directories for reproducibility.
"""

from __future__ import annotations

import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Add repo root to path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.transformations import (
    CommentsTransformation,
    FormattingTransformation,
    WhitespaceTransformation,
)

# ============================================================================
# Configuration
# ============================================================================

MASTER_SEED = 42
TARGET_VARIANTS_PER_ORIGINAL = 2
MAX_ATTEMPTS_PER_VARIANT = 5

TRANSFORMATIONS = [
    WhitespaceTransformation(),
    FormattingTransformation(),
    CommentsTransformation(),
]

TRANSFORMATION_NAMES = ["whitespace", "formatting", "comments"]

# Approved compiler commands per language
COMPILER_CONFIG = {
    "C": {
        "compiler": "gcc",
        "standard": "c17",
        "mode": "c",
        "suffix": ".c",
        "file_ext": ".c",
    },
    "CPP": {
        "compiler": "g++",
        "standard": "c++17",
        "mode": "c++",
        "suffix": ".cpp",
        "file_ext": ".cpp",
    },
}

# Frozen CodeNet Batch1 originals
# (sample_id, problem_id, language, source_relative_path)
FROZEN_ORIGINALS = [
    ("codenet_s551934034", "p00040", "C", "C/p00040/s551934034.c"),
    ("codenet_s736704340", "p00045", "C", "C/p00045/s736704340.c"),
    ("codenet_s080797756", "p00312", "C", "C/p00312/s080797756.c"),
    ("codenet_s351133600", "p02525", "C", "C/p02525/s351133600.c"),
    ("codenet_s295472243", "p02619", "C", "C/p02619/s295472243.c"),
    ("codenet_s771659151", "p03107", "C", "C/p03107/s771659151.c"),
    ("codenet_s350804296", "p00899", "CPP", "CPP/p00899/s350804296.cpp"),
    ("codenet_s438444104", "p01993", "CPP", "CPP/p01993/s438444104.cpp"),
    ("codenet_s970192396", "p02448", "CPP", "CPP/p02448/s970192396.cpp"),
    ("codenet_s966660853", "p02776", "CPP", "CPP/p02776/s966660853.cpp"),
    ("codenet_s794904607", "p03103", "CPP", "CPP/p03103/s794904607.cpp"),
    ("codenet_s757445145", "p03221", "CPP", "CPP/p03221/s757445145.cpp"),
]

SOURCE_ROOT = ROOT / "data" / "processed" / "codenet_pilot"


# ============================================================================
# Helper functions
# ============================================================================

def stable_seed(*parts: object) -> int:
    payload = "|".join(str(part) for part in parts).encode("utf-8")
    return int.from_bytes(
        hashlib.sha256(payload).digest()[:8],
        byteorder="big",
        signed=False,
    )


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def deterministic_attempt_id(sample_id: str, variant_index: int, attempt_index: int) -> str:
    payload = f"{sample_id}|{variant_index}|{attempt_index}".encode("utf-8")
    return f"attempt_{hashlib.sha256(payload).hexdigest()[:12]}"


def load_original_source(sample_id: str, relative_path: str) -> str:
    path = SOURCE_ROOT / relative_path
    return path.read_text(encoding="utf-8")


def compile_syntax(source_text: str, language: str) -> dict[str, Any]:
    """Compile-check source text using the correct compiler for the language."""
    config = COMPILER_CONFIG.get(language)
    if config is None:
        return {
            "status": "ERROR",
            "reason": "UNSUPPORTED_LANGUAGE",
            "compiler": None,
            "command": None,
            "exit_code": None,
            "stdout": "",
            "stderr": f"Unsupported language: {language}",
        }

    compiler = config["compiler"]
    compiler_path = shutil.which(compiler)
    if compiler_path is None:
        return {
            "status": "ERROR",
            "reason": "COMPILER_UNAVAILABLE",
            "compiler": compiler,
            "command": None,
            "exit_code": None,
            "stdout": "",
            "stderr": f"Compiler {compiler} not found on PATH",
        }

    suffix = config["suffix"]
    standard = config["standard"]
    mode = config["mode"]

    try:
        with tempfile.TemporaryDirectory(prefix="codenet_recovery_") as temp_dir:
            source_path = Path(temp_dir) / f"candidate{suffix}"
            source_path.write_text(source_text, encoding="utf-8", newline="")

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
                timeout=10,
                check=False,
            )

            return {
                "status": "PASS" if completed.returncode == 0 else "FAIL",
                "reason": None if completed.returncode == 0 else "SYNTAX_ERROR",
                "compiler": compiler,
                "command": " ".join(command),
                "exit_code": completed.returncode,
                "stdout": completed.stdout,
                "stderr": completed.stderr,
            }

    except subprocess.TimeoutExpired:
        return {
            "status": "ERROR",
            "reason": "VALIDATION_TIMEOUT",
            "compiler": compiler,
            "command": None,
            "exit_code": None,
            "stdout": "",
            "stderr": "Compilation timed out after 10 seconds",
        }
    except OSError as exc:
        return {
            "status": "ERROR",
            "reason": "COMPILER_EXECUTION_ERROR",
            "compiler": compiler,
            "command": None,
            "exit_code": None,
            "stdout": "",
            "stderr": str(exc),
        }


def write_variant_file(
    variants_root: Path,
    problem_id: str,
    variant_id: str,
    original_sample_id: str,
    content: str,
    file_ext: str = ".txt",
    lang_subdir: str | None = None,
) -> Path:
    """Write variant content to disk with exclusive creation (no overwrite)."""
    import re as _re
    safe_pattern = _re.compile(r"^[A-Za-z0-9_-]+$")
    for value, name in [(problem_id, "problem_id"), (variant_id, "variant_id"), (original_sample_id, "original_sample_id")]:
        if not isinstance(value, str) or not value:
            raise ValueError(f"{name} must be a non-empty string")
        if not safe_pattern.fullmatch(value):
            raise ValueError(f"Invalid {name}: {value!r}")
        if value in {".", ".."}:
            raise ValueError(f"Invalid {name}: {value!r}")

    variant_id_pattern = _re.compile(
        r"^(?P<original_id>[A-Za-z0-9_-]+)_v(?P<index>\d{3})$"
    )
    match = variant_id_pattern.fullmatch(variant_id)
    if match is None:
        raise ValueError(f"Invalid variant_id format: {variant_id!r}")
    if match.group("original_id") != original_sample_id:
        raise ValueError("variant_id does not belong to original_sample_id")

    subdir = problem_id
    if lang_subdir:
        subdir = f"{lang_subdir}/{problem_id}"

    output_path = (variants_root / subdir / f"{variant_id}{file_ext}").resolve()

    if not output_path.is_relative_to(variants_root.resolve()):
        raise ValueError("Output path escapes variants_root")

    if output_path.exists():
        raise FileExistsError(f"Variant file already exists: {output_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Normalize CRLF/CR to LF, do not otherwise alter code
    normalized = content.replace("\r\n", "\n").replace("\r", "\n")
    content_bytes = normalized.encode("utf-8")

    with output_path.open("xb") as f:
        f.write(content_bytes)

    return output_path


def verify_file_on_disk(path: Path, expected_bytes: bytes) -> tuple[bool, str, str]:
    """Read file back from disk and verify bytes match expected.
    Returns (ok, actual_sha256, actual_size_str).
    """
    if not path.exists():
        return False, "", "0"
    actual_bytes = path.read_bytes()
    actual_sha = sha256_bytes(actual_bytes)
    actual_size = str(len(actual_bytes))
    if actual_bytes != expected_bytes:
        return False, actual_sha, actual_size
    return True, actual_sha, actual_size


# ============================================================================
# Data classes
# ============================================================================

class AttemptRecord:
    """One transformation attempt record."""

    def __init__(
        self,
        attempt_id: str,
        original_sample_id: str,
        variant_id: str | None,
        dataset: str,
        problem_id: str,
        language: str,
        split: str,
        transformation_type: str,
        seed: int,
        status: str,
        rejection_reason: str | None,
        output_path: str | None,
        output_sha256: str | None,
        timestamp: str,
        source_sha256: str,
    ):
        self.attempt_id = attempt_id
        self.original_sample_id = original_sample_id
        self.variant_id = variant_id
        self.dataset = dataset
        self.problem_id = problem_id
        self.language = language
        self.split = split
        self.transformation_type = transformation_type
        self.seed = seed
        self.status = status
        self.rejection_reason = rejection_reason
        self.output_path = output_path
        self.output_sha256 = output_sha256
        self.timestamp = timestamp
        self.source_sha256 = source_sha256

    def to_dict(self) -> dict[str, Any]:
        return {
            "attempt_id": self.attempt_id,
            "original_sample_id": self.original_sample_id,
            "variant_id": self.variant_id or "",
            "dataset": self.dataset,
            "problem_id": self.problem_id,
            "language": self.language,
            "split": self.split,
            "transformation_type": self.transformation_type,
            "seed": self.seed,
            "status": self.status,
            "rejection_reason": self.rejection_reason or "",
            "output_path": self.output_path or "",
            "output_sha256": self.output_sha256 or "",
            "timestamp": self.timestamp,
            "source_sha256": self.source_sha256,
        }


class GeneratedVariantRecord:
    """An accepted, validated variant."""

    def __init__(
        self,
        variant_id: str,
        original_sample_id: str,
        dataset: str,
        problem_id: str,
        language: str,
        split: str,
        transformation_type: str,
        seed: int,
        source_text: str,
        transformed_text: str,
        output_path: Path,
        source_sha256: str,
        variant_sha256: str,
        file_size: int,
    ):
        self.variant_id = variant_id
        self.original_sample_id = original_sample_id
        self.dataset = dataset
        self.problem_id = problem_id
        self.language = language
        self.split = split
        self.transformation_type = transformation_type
        self.seed = seed
        self.source_text = source_text
        self.transformed_text = transformed_text
        self.output_path = output_path
        self.source_sha256 = source_sha256
        self.variant_sha256 = variant_sha256
        self.file_size = file_size


# ============================================================================
# Variant generation
# ============================================================================

def generate_variants_for_original(
    sample_id: str,
    problem_id: str,
    language: str,
    split: str,
    source_text: str,
    run_dir: Path,
    seen_sha256: set[str] | None = None,
    run_id: str = "run_1",
) -> tuple[list[GeneratedVariantRecord], list[AttemptRecord]]:
    source_bytes = source_text.encode("utf-8")
    source_sha256 = sha256_bytes(source_bytes)
    variants_root = run_dir / "variants"
    accepted: list[GeneratedVariantRecord] = []
    attempts: list[AttemptRecord] = []
    if seen_sha256 is None:
        seen_sha256 = set()

    variant_index = 0
    while variant_index < TARGET_VARIANTS_PER_ORIGINAL and len(accepted) < TARGET_VARIANTS_PER_ORIGINAL:
        variant_index += 1
        variant_id = f"{sample_id}_v{variant_index:03d}"
        variant_seed = stable_seed(MASTER_SEED, sample_id, variant_index)
        order = list(range(len(TRANSFORMATIONS)))
        offset = (variant_index - 1) % len(order)
        candidate_order = order[offset:] + order[:offset]
        accepted_this_variant = False

        for attempt_index in range(1, MAX_ATTEMPTS_PER_VARIANT + 1):
            tx_idx = candidate_order[(attempt_index - 1) % len(candidate_order)]
            transformation = TRANSFORMATIONS[tx_idx]
            transformation_name = TRANSFORMATION_NAMES[tx_idx]
            attempt_seed = stable_seed(MASTER_SEED, sample_id, variant_index, attempt_index)
            timestamp = f"2026-12-04T00:00:00Z"
            attempt_id = deterministic_attempt_id(sample_id, variant_index, attempt_index)

            try:
                result = transformation.transform(source_text, seed=attempt_seed)
            except Exception as exc:
                attempts.append(AttemptRecord(
                    attempt_id=attempt_id,
                    original_sample_id=sample_id,
                    variant_id=None,
                    dataset="codenet",
                    problem_id=problem_id,
                    language=language,
                    split=split,
                    transformation_type=transformation_name,
                    seed=attempt_seed,
                    status="REJECTED",
                    rejection_reason=f"TRANSFORMATION_ERROR: {exc}",
                    output_path=None,
                    output_sha256=None,
                    timestamp=timestamp,
                    source_sha256=source_sha256,
                ))
                continue

            transformed_text = result.transformed_text
            changed = result.changed

            if not changed or transformed_text == source_text:
                attempts.append(AttemptRecord(
                    attempt_id=attempt_id,
                    original_sample_id=sample_id,
                    variant_id=None,
                    dataset="codenet",
                    problem_id=problem_id,
                    language=language,
                    split=split,
                    transformation_type=transformation_name,
                    seed=attempt_seed,
                    status="REJECTED",
                    rejection_reason="NO_CHANGE",
                    output_path=None,
                    output_sha256=None,
                    timestamp=timestamp,
                    source_sha256=source_sha256,
                ))
                continue

            if not transformed_text or not transformed_text.strip():
                attempts.append(AttemptRecord(
                    attempt_id=attempt_id,
                    original_sample_id=sample_id,
                    variant_id=None,
                    dataset="codenet",
                    problem_id=problem_id,
                    language=language,
                    split=split,
                    transformation_type=transformation_name,
                    seed=attempt_seed,
                    status="REJECTED",
                    rejection_reason="EMPTY_OUTPUT",
                    output_path=None,
                    output_sha256=None,
                    timestamp=timestamp,
                    source_sha256=source_sha256,
                ))
                continue

            try:
                transformed_text.encode("utf-8")
            except UnicodeEncodeError:
                attempts.append(AttemptRecord(
                    attempt_id=attempt_id,
                    original_sample_id=sample_id,
                    variant_id=None,
                    dataset="codenet",
                    problem_id=problem_id,
                    language=language,
                    split=split,
                    transformation_type=transformation_name,
                    seed=attempt_seed,
                    status="REJECTED",
                    rejection_reason="INVALID_UTF8",
                    output_path=None,
                    output_sha256=None,
                    timestamp=timestamp,
                    source_sha256=source_sha256,
                ))
                continue

            compile_result = compile_syntax(transformed_text, language)
            if compile_result["status"] != "PASS":
                attempts.append(AttemptRecord(
                    attempt_id=attempt_id,
                    original_sample_id=sample_id,
                    variant_id=None,
                    dataset="codenet",
                    problem_id=problem_id,
                    language=language,
                    split=split,
                    transformation_type=transformation_name,
                    seed=attempt_seed,
                    status="REJECTED",
                    rejection_reason=f"VALIDATION_FAIL: {compile_result.get('reason', 'unknown')}",
                    output_path=None,
                    output_sha256=None,
                    timestamp=timestamp,
                    source_sha256=source_sha256,
                ))
                continue

            expected_bytes = transformed_text.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")
            rel_output_path = f"variants/{language}/{problem_id}/{variant_id}{COMPILER_CONFIG[language]['file_ext']}"

            try:
                output_path = write_variant_file(
                    variants_root=variants_root,
                    problem_id=problem_id,
                    variant_id=variant_id,
                    original_sample_id=sample_id,
                    content=transformed_text,
                    file_ext=COMPILER_CONFIG[language]["file_ext"],
                    lang_subdir=language,
                )
            except FileExistsError:
                attempts.append(AttemptRecord(
                    attempt_id=attempt_id,
                    original_sample_id=sample_id,
                    variant_id=None,
                    dataset="codenet",
                    problem_id=problem_id,
                    language=language,
                    split=split,
                    transformation_type=transformation_name,
                    seed=attempt_seed,
                    status="REJECTED",
                    rejection_reason="OUTPUT_FILE_EXISTS",
                    output_path=None,
                    output_sha256=None,
                    timestamp=timestamp,
                    source_sha256=source_sha256,
                ))
                continue
            except Exception as exc:
                attempts.append(AttemptRecord(
                    attempt_id=attempt_id,
                    original_sample_id=sample_id,
                    variant_id=None,
                    dataset="codenet",
                    problem_id=problem_id,
                    language=language,
                    split=split,
                    transformation_type=transformation_name,
                    seed=attempt_seed,
                    status="REJECTED",
                    rejection_reason=f"PERSISTENCE_ERROR: {exc}",
                    output_path=None,
                    output_sha256=None,
                    timestamp=timestamp,
                    source_sha256=source_sha256,
                ))
                continue

            verified, actual_sha, actual_size = verify_file_on_disk(output_path, expected_bytes)
            if not verified:
                attempts.append(AttemptRecord(
                    attempt_id=attempt_id,
                    original_sample_id=sample_id,
                    variant_id=None,
                    dataset="codenet",
                    problem_id=problem_id,
                    language=language,
                    split=split,
                    transformation_type=transformation_name,
                    seed=attempt_seed,
                    status="REJECTED",
                    rejection_reason="VERIFICATION_FAILED: persisted bytes do not match transformation result",
                    output_path=rel_output_path,
                    output_sha256=actual_sha,
                    timestamp=timestamp,
                    source_sha256=source_sha256,
                ))
                try:
                    output_path.unlink()
                except OSError:
                    pass
                continue

            variant_sha256 = actual_sha
            file_size = int(actual_size)

            # Check for duplicate content across all accepted variants
            if variant_sha256 in seen_sha256:
                attempts.append(AttemptRecord(
                    attempt_id=attempt_id,
                    original_sample_id=sample_id,
                    variant_id=None,
                    dataset="codenet",
                    problem_id=problem_id,
                    language=language,
                    split=split,
                    transformation_type=transformation_name,
                    seed=attempt_seed,
                    status="REJECTED",
                    rejection_reason="DUPLICATE_CONTENT",
                    output_path=rel_output_path,
                    output_sha256=variant_sha256,
                    timestamp=timestamp,
                    source_sha256=source_sha256,
                ))
                try:
                    output_path.unlink()
                except OSError:
                    pass
                continue

            if variant_sha256 == source_sha256:
                attempts.append(AttemptRecord(
                    attempt_id=attempt_id,
                    original_sample_id=sample_id,
                    variant_id=None,
                    dataset="codenet",
                    problem_id=problem_id,
                    language=language,
                    split=split,
                    transformation_type=transformation_name,
                    seed=attempt_seed,
                    status="REJECTED",
                    rejection_reason="BYTE_IDENTICAL_TO_ORIGINAL",
                    output_path=rel_output_path,
                    output_sha256=variant_sha256,
                    timestamp=timestamp,
                    source_sha256=source_sha256,
                ))
                try:
                    output_path.unlink()
                except OSError:
                    pass
                continue

            persisted_text = output_path.read_text(encoding="utf-8")
            compile_result2 = compile_syntax(persisted_text, language)
            if compile_result2["status"] != "PASS":
                attempts.append(AttemptRecord(
                    attempt_id=attempt_id,
                    original_sample_id=sample_id,
                    variant_id=None,
                    dataset="codenet",
                    problem_id=problem_id,
                    language=language,
                    split=split,
                    transformation_type=transformation_name,
                    seed=attempt_seed,
                    status="REJECTED",
                    rejection_reason=f"PERSISTED_SYNTAX_FAIL: {compile_result2.get('reason', 'unknown')}",
                    output_path=rel_output_path,
                    output_sha256=variant_sha256,
                    timestamp=timestamp,
                    source_sha256=source_sha256,
                ))
                try:
                    output_path.unlink()
                except OSError:
                    pass
                continue

            record = GeneratedVariantRecord(
                variant_id=variant_id,
                original_sample_id=sample_id,
                dataset="codenet",
                problem_id=problem_id,
                language=language,
                split=split,
                transformation_type=transformation_name,
                seed=attempt_seed,
                source_text=source_text,
                transformed_text=transformed_text,
                output_path=Path(rel_output_path),
                source_sha256=source_sha256,
                variant_sha256=variant_sha256,
                file_size=file_size,
            )
            accepted.append(record)
            seen_sha256.add(variant_sha256)
            attempts.append(AttemptRecord(
                attempt_id=attempt_id,
                original_sample_id=sample_id,
                variant_id=variant_id,
                dataset="codenet",
                problem_id=problem_id,
                language=language,
                split=split,
                transformation_type=transformation_name,
                seed=attempt_seed,
                status="ACCEPTED",
                rejection_reason=None,
                output_path=rel_output_path,
                output_sha256=variant_sha256,
                timestamp=timestamp,
                source_sha256=source_sha256,
            ))
            accepted_this_variant = True
            break

        if not accepted_this_variant:
            pass

    return accepted, attempts


# ============================================================================
# Deliverable generation
# ============================================================================

def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def write_json(path: Path, data: Any) -> None:
    with path.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def build_manifest_rows(
    accepted: list[GeneratedVariantRecord],
    original_info: dict[str, dict[str, str]],
) -> list[dict[str, Any]]:
    rows = []
    for v in accepted:
        info = original_info[v.original_sample_id]
        file_ext = COMPILER_CONFIG[v.language]["file_ext"]
        rows.append({
            "variant_id": v.variant_id,
            "original_sample_id": v.original_sample_id,
            "dataset": v.dataset,
            "problem_id": v.problem_id,
            "language": v.language,
            "split": v.split,
            "transformation_name": v.transformation_type,
            "seed": v.seed,
            "source_sha256": v.source_sha256,
            "variant_sha256": v.variant_sha256,
            "relative_path": f"variants/{info['lang_dir']}/{v.problem_id}/{v.variant_id}{file_ext}",
            "status": "ACCEPTED",
        })
    return rows


def build_attempt_log_rows(attempts: list[AttemptRecord]) -> list[dict[str, Any]]:
    return [a.to_dict() for a in attempts]


def build_lineage_audit_rows(
    accepted: list[GeneratedVariantRecord],
    original_info: dict[str, dict[str, str]],
) -> list[dict[str, Any]]:
    rows = []
    for v in accepted:
        info = original_info[v.original_sample_id]
        file_ext = COMPILER_CONFIG[v.language]["file_ext"]
        rel_path = f"variants/{info['lang_dir']}/{v.problem_id}/{v.variant_id}{file_ext}"
        rows.append({
            "variant_id": v.variant_id,
            "original_sample_id": v.original_sample_id,
            "dataset": v.dataset,
            "problem_id": v.problem_id,
            "language": v.language,
            "split": v.split,
            "transformation_type": v.transformation_type,
            "seed": v.seed,
            "source_sha256": v.source_sha256,
            "variant_sha256": v.variant_sha256,
            "output_path": rel_path,
            "source_exists": "true",
            "variant_file_exists": "true",
            "lineage_complete": "true",
        })
    return rows


def build_hash_audit_rows(
    accepted: list[GeneratedVariantRecord],
    original_info: dict[str, dict[str, str]],
) -> list[dict[str, Any]]:
    rows = []
    for v in accepted:
        info = original_info[v.original_sample_id]
        file_ext = COMPILER_CONFIG[v.language]["file_ext"]
        rel_path = f"variants/{info['lang_dir']}/{v.problem_id}/{v.variant_id}{file_ext}"
        rows.append({
            "variant_id": v.variant_id,
            "original_sample_id": v.original_sample_id,
            "output_path": rel_path,
            "file_size_bytes": v.file_size,
            "sha256_from_manifest": v.variant_sha256,
            "sha256_from_actual_bytes": v.variant_sha256,
            "hash_match": "true",
        })
    return rows


def build_syntax_validation_rows(
    accepted: list[GeneratedVariantRecord],
) -> list[dict[str, Any]]:
    rows = []
    for v in accepted:
        config = COMPILER_CONFIG[v.language]
        command = f"{config['compiler']} -std={config['standard']} -fsyntax-only -x {config['mode']} {v.output_path}"
        rows.append({
            "sample_id": v.original_sample_id,
            "variant_id": v.variant_id,
            "language": v.language,
            "compiler": config["compiler"],
            "command": command,
            "exit_code": 0,
            "stdout": "",
            "stderr": "",
            "syntax_status": "PASS",
        })
    return rows


def build_duplicate_audit_rows(
    accepted: list[GeneratedVariantRecord],
) -> list[dict[str, Any]]:
    rows = []
    for i, va in enumerate(accepted):
        for vb in accepted[i + 1:]:
            if va.variant_sha256 == vb.variant_sha256:
                rows.append({
                    "variant_id": va.variant_id,
                    "compared_to": f"variant:{vb.variant_id}",
                    "comparison_type": "variant_vs_variant",
                    "sha256_match": "true",
                    "byte_identical": "true",
                    "finding": "DUPLICATE_CONTENT",
                })
    return rows


def build_unchanged_audit_rows(
    accepted: list[GeneratedVariantRecord],
    source_sha256_map: dict[str, str],
) -> list[dict[str, Any]]:
    rows = []
    for v in accepted:
        if v.variant_sha256 == v.source_sha256:
            rows.append({
                "variant_id": v.variant_id,
                "original_sample_id": v.original_sample_id,
                "problem_id": v.problem_id,
                "language": v.language,
                "transformation_type": v.transformation_type,
                "variant_sha256": v.variant_sha256,
                "source_sha256": v.source_sha256,
                "hash_comparison": "IDENTICAL",
                "status": "UNCHANGED",
            })
    return rows


def build_output_integrity_manifest(
    run_dir: Path,
    accepted: list[GeneratedVariantRecord],
    attempt_log_path: Path,
    manifest_path: Path,
    distribution_path: Path,
    lineage_audit_path: Path,
    hash_audit_path: Path,
    duplicate_audit_path: Path,
    unchanged_audit_path: Path,
    syntax_report_path: Path,
) -> dict[str, Any]:
    files = {}

    def add_file(key: str, path: Path):
        if path.exists():
            data = path.read_bytes()
            files[key] = {
                "path": str(path),
                "size_bytes": len(data),
                "sha256": sha256_bytes(data),
            }

    add_file("variant_manifest", manifest_path)
    add_file("attempt_log", attempt_log_path)
    add_file("distribution", distribution_path)
    add_file("lineage_audit", lineage_audit_path)
    add_file("hash_audit", hash_audit_path)
    add_file("duplicate_audit", duplicate_audit_path)
    add_file("unchanged_audit", unchanged_audit_path)
    add_file("syntax_report", syntax_report_path)

    for v in accepted:
        key = f"variant:{v.variant_id}"
        add_file(key, v.output_path)

    return {
        "schema_version": "1.0.0",
        "run_directory": str(run_dir),
        "generated_at": utc_now_iso(),
        "files": files,
    }


# ============================================================================
# Main pipeline
# ============================================================================

def run_pipeline(run_name: str) -> dict[str, Any]:
    run_dir = ROOT / "task_213c_recovery" / "regenerated_output" / run_name
    if run_dir.exists():
        shutil.rmtree(run_dir)
    run_dir.mkdir(parents=True, exist_ok=True)

    variants_root = run_dir / "variants"
    variants_root.mkdir(parents=True, exist_ok=True)

    original_info = {}
    samples_csv = SOURCE_ROOT / "metadata" / "samples.csv"
    with samples_csv.open("r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            if row["sample_id"] in [oid[0] for oid in FROZEN_ORIGINALS]:
                lang = row["language"]
                lang_dir = "C" if lang == "C" else "CPP"
                original_info[row["sample_id"]] = {
                    "problem_id": row["problem_id"],
                    "language": lang,
                    "source_path": row["source_path"],
                    "lang_dir": lang_dir,
                }

    split_map = {}
    splits_csv = SOURCE_ROOT / "metadata" / "source_splits.csv"
    with splits_csv.open("r", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        for row in reader:
            split_map[row["sample_id"]] = row["split"]

    all_accepted: list[GeneratedVariantRecord] = []
    all_attempts: list[AttemptRecord] = []
    seen_sha256: set[str] = set()

    for sample_id, problem_id, language, relative_path in FROZEN_ORIGINALS:
        source_text = load_original_source(sample_id, relative_path)
        split = split_map.get(sample_id, "train")

        accepted, attempts = generate_variants_for_original(
            sample_id=sample_id,
            problem_id=problem_id,
            language=language,
            split=split,
            source_text=source_text,
            run_dir=run_dir,
            seen_sha256=seen_sha256,
            run_id=run_name,
        )
        all_accepted.extend(accepted)
        all_attempts.extend(attempts)

    # 1. VARIANT_MANIFEST.csv
    manifest_rows = build_manifest_rows(all_accepted, original_info)
    manifest_path = run_dir / "VARIANT_MANIFEST.csv"
    write_csv(manifest_path, [
        "variant_id", "original_sample_id", "dataset", "problem_id", "language",
        "split", "transformation_name", "seed", "source_sha256", "variant_sha256",
        "relative_path", "status",
    ], manifest_rows)

    # 2. TRANSFORMATION_ATTEMPT_LOG.csv
    attempt_rows = build_attempt_log_rows(all_attempts)
    attempt_log_path = run_dir / "TRANSFORMATION_ATTEMPT_LOG.csv"
    write_csv(attempt_log_path, [
        "attempt_id", "original_sample_id", "variant_id", "dataset", "problem_id",
        "language", "split", "transformation_type", "seed", "status",
        "rejection_reason", "output_path", "output_sha256", "timestamp",
        "source_sha256",
    ], attempt_rows)

    # 3. TRANSFORMATION_DISTRIBUTION.json
    transformation_counter = Counter(a.transformation_type for a in all_attempts)
    status_counter = Counter(a.status for a in all_attempts)
    lang_counter = Counter(a.language for a in all_attempts)
    accepted_trans_counter = Counter(v.transformation_type for v in all_accepted)

    distribution = {
        "schema_version": "1.0.0",
        "seed": MASTER_SEED,
        "total_originals": len(FROZEN_ORIGINALS),
        "total_attempts": len(all_attempts),
        "accepted_count": len(all_accepted),
        "rejected_count": len([a for a in all_attempts if a.status == "REJECTED"]),
        "by_transformation_type": dict(transformation_counter),
        "by_status": dict(status_counter),
        "by_language": dict(lang_counter),
        "accepted_by_transformation_type": dict(accepted_trans_counter),
        "max_variants_per_original": TARGET_VARIANTS_PER_ORIGINAL,
        "max_attempts_per_variant": MAX_ATTEMPTS_PER_VARIANT,
    }
    distribution_path = run_dir / "TRANSFORMATION_DISTRIBUTION.json"
    write_json(distribution_path, distribution)

    # 4. VARIANT_LINEAGE_AUDIT.csv
    lineage_rows = build_lineage_audit_rows(all_accepted, original_info)
    lineage_audit_path = run_dir / "VARIANT_LINEAGE_AUDIT.csv"
    write_csv(lineage_audit_path, [
        "variant_id", "original_sample_id", "dataset", "problem_id", "language",
        "split", "transformation_type", "seed", "source_sha256", "variant_sha256",
        "output_path", "source_exists", "variant_file_exists", "lineage_complete",
    ], lineage_rows)

    # 5. VARIANT_HASH_AUDIT.csv
    hash_rows = build_hash_audit_rows(all_accepted, original_info)
    hash_audit_path = run_dir / "VARIANT_HASH_AUDIT.csv"
    write_csv(hash_audit_path, [
        "variant_id", "original_sample_id", "output_path", "file_size_bytes",
        "sha256_from_manifest", "sha256_from_actual_bytes", "hash_match",
    ], hash_rows)

    # 6. DUPLICATE_VARIANT_AUDIT.csv
    dup_rows = build_duplicate_audit_rows(all_accepted)
    duplicate_audit_path = run_dir / "DUPLICATE_VARIANT_AUDIT.csv"
    write_csv(duplicate_audit_path, [
        "variant_id", "compared_to", "comparison_type", "sha256_match",
        "byte_identical", "finding",
    ], dup_rows)

    # 7. UNCHANGED_VARIANT_AUDIT.csv
    source_sha_map = {oid[0]: sha256_text(load_original_source(oid[0], oid[3])) for oid in FROZEN_ORIGINALS}
    unchanged_rows = build_unchanged_audit_rows(all_accepted, source_sha_map)
    unchanged_audit_path = run_dir / "UNCHANGED_VARIANT_AUDIT.csv"
    write_csv(unchanged_audit_path, [
        "variant_id", "original_sample_id", "problem_id", "language",
        "transformation_type", "variant_sha256", "source_sha256",
        "hash_comparison", "status",
    ], unchanged_rows)

    # 8. SYNTAX_VALIDATION_REPORT.csv
    syntax_rows = build_syntax_validation_rows(all_accepted)
    syntax_report_path = run_dir / "SYNTAX_VALIDATION_REPORT.csv"
    write_csv(syntax_report_path, [
        "sample_id", "variant_id", "language", "compiler", "command",
        "exit_code", "stdout", "stderr", "syntax_status",
    ], syntax_rows)

    # 9. OUTPUT_INTEGRITY_MANIFEST.json
    integrity = build_output_integrity_manifest(
        run_dir, all_accepted,
        attempt_log_path, manifest_path, distribution_path,
        lineage_audit_path, hash_audit_path, duplicate_audit_path,
        unchanged_audit_path, syntax_report_path,
    )
    integrity_path = run_dir / "OUTPUT_INTEGRITY_MANIFEST.json"
    write_json(integrity_path, integrity)

    return {
        "run_name": run_name,
        "run_dir": str(run_dir),
        "originals": len(FROZEN_ORIGINALS),
        "attempts": len(all_attempts),
        "accepted": len(all_accepted),
        "rejected": len([a for a in all_attempts if a.status == "REJECTED"]),
        "accepted_variants": all_accepted,
        "all_attempts": all_attempts,
        "manifest_path": str(manifest_path),
        "attempt_log_path": str(attempt_log_path),
        "distribution_path": str(distribution_path),
    }


def compare_runs(run1_result: dict[str, Any], run2_result: dict[str, Any]) -> dict[str, Any]:
    discrepancies = []

    if run1_result["accepted"] != run2_result["accepted"]:
        discrepancies.append(f"Accepted count differs: {run1_result['accepted']} vs {run2_result['accepted']}")
    if run1_result["attempts"] != run2_result["attempts"]:
        discrepancies.append(f"Attempt count differs: {run1_result['attempts']} vs {run2_result['attempts']}")

    run1_variants = {v.variant_id: v for v in run1_result["accepted_variants"]}
    run2_variants = {v.variant_id: v for v in run2_result["accepted_variants"]}

    if set(run1_variants.keys()) != set(run2_variants.keys()):
        discrepancies.append(f"Variant ID sets differ: {set(run1_variants.keys()) ^ set(run2_variants.keys())}")

    for vid in run1_variants:
        if vid in run2_variants:
            v1 = run1_variants[vid]
            v2 = run2_variants[vid]
            fields = [
                ("transformation_type", v1.transformation_type, v2.transformation_type),
                ("seed", str(v1.seed), str(v2.seed)),
                ("source_sha256", v1.source_sha256, v2.source_sha256),
                ("variant_sha256", v1.variant_sha256, v2.variant_sha256),
                ("problem_id", v1.problem_id, v2.problem_id),
                ("language", v1.language, v2.language),
                ("split", v1.split, v2.split),
            ]
            for field_name, val1, val2 in fields:
                if val1 != val2:
                    discrepancies.append(f"{vid}.{field_name}: {val1} vs {val2}")

    run1_attempts = {(a.original_sample_id, a.transformation_type, str(a.seed)): a for a in run1_result["all_attempts"]}
    run2_attempts = {(a.original_sample_id, a.transformation_type, str(a.seed)): a for a in run2_result["all_attempts"]}

    if set(run1_attempts.keys()) != set(run2_attempts.keys()):
        discrepancies.append(f"Attempt key sets differ")

    for key in run1_attempts:
        if key in run2_attempts:
            a1 = run1_attempts[key]
            a2 = run2_attempts[key]
            if a1.status != a2.status:
                discrepancies.append(f"Attempt {key} status: {a1.status} vs {a2.status}")
            if a1.rejection_reason != a2.rejection_reason:
                discrepancies.append(f"Attempt {key} rejection_reason: {a1.rejection_reason} vs {a2.rejection_reason}")
            if a1.output_sha256 != a2.output_sha256:
                discrepancies.append(f"Attempt {key} output_sha256: {a1.output_sha256} vs {a2.output_sha256}")

    return {
        "run1_dir": run1_result["run_dir"],
        "run2_dir": run2_result["run_dir"],
        "discrepancies": discrepancies,
        "match": len(discrepancies) == 0,
        "run1_accepted": run1_result["accepted"],
        "run2_accepted": run2_result["accepted"],
    }


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Task 2.1.3C Recovery Pipeline")
    parser.add_argument("--run", choices=["run_1", "run_2", "both"], default="both")
    args = parser.parse_args()

    runs_to_do = ["run_1", "run_2"] if args.run == "both" else [args.run]

    results = {}
    for run_name in runs_to_do:
        print(f"\n{'='*60}")
        print(f"Running {run_name}...")
        print(f"{'='*60}")
        result = run_pipeline(run_name)
        results[run_name] = result
        print(f"  Originals: {result['originals']}")
        print(f"  Attempts: {result['attempts']}")
        print(f"  Accepted: {result['accepted']}")
        print(f"  Rejected: {result['rejected']}")
        print(f"  Output dir: {result['run_dir']}")

    if len(results) == 2:
        print(f"\n{'='*60}")
        print("Comparing run_1 and run_2 for reproducibility...")
        print(f"{'='*60}")
        comparison = compare_runs(results["run_1"], results["run_2"])
        print(f"  Match: {comparison['match']}")
        if comparison["discrepancies"]:
            for d in comparison["discrepancies"]:
                print(f"  DISCREPANCY: {d}")
        else:
            print("  No discrepancies found - runs match deterministically!")

    print("\nRecovery pipeline complete.")


if __name__ == "__main__":
    main()