from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable

from src.safety.safe_persistence import (
    CollisionMode,
    CommitState,
    PersistenceStatus,
    SafePersistence,
    VerificationState,
)


def json_bytes(payload: Any) -> bytes:
    return (
        json.dumps(
            payload,
            ensure_ascii=False,
            allow_nan=False,
            sort_keys=True,
            separators=(",", ":"),
        )
        + "\n"
    ).encode("utf-8")


def persist_verified_json(path: Path, payload: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = json_bytes(payload)
    result = SafePersistence.persist_bytes(
        destination=path.absolute(),
        payload=encoded,
        authorized_root=path.parent.resolve(),
        collision_mode=CollisionMode.REPLACE,
        validator=lambda artifact: artifact.read_bytes() == encoded,
        verification_required=True,
    )
    if (
        result.status
        not in (
            PersistenceStatus.COMMITTED,
            PersistenceStatus.COMMITTED_WITH_WARNINGS,
        )
        or result.commit_state is not CommitState.COMMITTED
        or result.verification_state is not VerificationState.PASSED
        or not result.verified
    ):
        raise OSError(
            result.primary_error
            or f"Verified JSON persistence failed: {result.status.value}"
        )
    try:
        committed = path.read_bytes()
    except OSError as exc:
        raise OSError(
            f"Cannot read JSON artifact after commit: {path}"
        ) from exc
    if committed != encoded:
        raise OSError(
            f"JSON artifact differs from committed payload: {path}"
        )
    return path


def read_json_object(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read JSON stage artifact: {path}") from exc
    if not isinstance(payload, dict):
        raise ValueError(f"JSON stage artifact must be an object: {path}")
    return payload


def loaded_sample_index(
    samples: Iterable[Any],
    *,
    source_root: Path,
) -> dict[str, Any]:
    records = []
    for sample in sorted(
        samples,
        key=lambda item: (item.problem_id, item.sample_id),
    ):
        try:
            relative_path = sample.source_path.resolve().relative_to(
                source_root.resolve()
            )
        except (AttributeError, OSError, ValueError) as exc:
            raise ValueError(
                f"Loaded sample source is outside source_root: "
                f"{getattr(sample, 'sample_id', '<unknown>')}"
            ) from exc
        records.append(
            {
                "sample_id": sample.sample_id,
                "problem_id": sample.problem_id,
                "source_id": sample.source_id,
                "original_sample_id": sample.original_sample_id,
                "language": sample.language,
                "split": sample.split,
                "source_path": relative_path.as_posix(),
                "status": "success",
                "sha256": sample.sha256,
                "schema_version": sample.schema_version,
            }
        )
    if not records:
        raise ValueError("Sample loading produced no usable samples.")
    if len({record["sample_id"] for record in records}) != len(records):
        raise ValueError("Sample loading produced duplicate sample IDs.")
    return {
        "schema_version": "loaded-samples/1.0.0",
        "samples": records,
    }
