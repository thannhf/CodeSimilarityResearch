"""Portable, verified input to Phase II."""

from collections import Counter
from collections.abc import Iterable, Mapping
from contextlib import contextmanager
import csv
from dataclasses import asdict, dataclass, fields
import hashlib
import io
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from src.data.final_dataset_validator import FinalDatasetValidator
from src.data.pair_models import PairRecord, PairSplit, PairType


PAIR_COLUMNS = tuple(field.name for field in fields(PairRecord))
SOURCE_COLUMNS = ("sample_id", "source_id", "problem_id", "split", "path", "sha256")
INDEX_FILES = ("pair_index.csv", "sources.csv", *(f"splits/{split.value}.csv" for split in PairSplit))


@dataclass(frozen=True)
class FrozenSource:
    source_id: str
    problem_id: str
    split: PairSplit
    text: str


@dataclass(frozen=True)
class FrozenPairs:
    pairs: tuple[PairRecord, ...]
    sources: Mapping[str, FrozenSource]
    fingerprint: str


@contextmanager
def staged_run(output: Path):
    """Publish a complete run by renaming within the destination filesystem."""
    output = output.absolute()
    if os.path.lexists(output):
        raise FileExistsError(f"Output already exists: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".staging-") as temporary:
        stage = Path(temporary) / "run"
        stage.mkdir()
        yield stage
        if os.path.lexists(output):
            raise FileExistsError(f"Output already exists: {output}")
        stage.rename(output)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def write_csv(path: Path, columns: Iterable[str], rows: Iterable[Mapping]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=tuple(columns), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def pair_row(pair: PairRecord) -> dict:
    return {**asdict(pair), "pair_type": pair.pair_type.value, "split": pair.split.value}


def _rows(data: bytes, columns: tuple[str, ...], name: str) -> list[dict[str, str]]:
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""), strict=True)
    if reader.fieldnames != list(columns):
        raise ValueError(f"Invalid columns in {name}")
    rows = list(reader)
    if any(None in row or None in row.values() for row in rows):
        raise ValueError(f"Invalid row length in {name}")
    return rows


def validate_snapshot(pairs: tuple[PairRecord, ...], sources: Mapping[str, FrozenSource]) -> None:
    report = FinalDatasetValidator().validate(pairs)
    if report.issues:
        details = ", ".join(issue.code for issue in report.issues)
        raise ValueError(f"Final dataset validation failed: {details}")

    counts = Counter((pair.split, pair.label) for pair in pairs)
    for split in PairSplit:
        if not counts[split, 0] or not counts[split, 1]:
            raise ValueError(f"{split.value} must contain both positive and negative pairs")

    groups: dict[tuple[str, str], PairSplit] = {}
    for sample_id, source in sources.items():
        if not all((sample_id.strip(), source.source_id.strip(), source.problem_id.strip(), source.text.strip())):
            raise ValueError(f"Incomplete source record: {sample_id}")
        for group in (
            ("source lineage", source.source_id),
            ("problem", source.problem_id),
            ("identical source content", sha256(source.text.encode("utf-8"))),
        ):
            if groups.setdefault(group, source.split) != source.split:
                raise ValueError(f"Split leakage via {group[0]} at sample {sample_id}")

    for pair in pairs:
        for sample_id, lineage, problem in (
            (pair.sample_a_id, pair.source_a_id, pair.problem_a_id),
            (pair.sample_b_id, pair.source_b_id, pair.problem_b_id),
        ):
            source = sources.get(sample_id)
            if source is None or (source.source_id, source.problem_id, source.split) != (lineage, problem, pair.split):
                raise ValueError(f"Mismatched source {sample_id} for pair {pair.pair_id}")
        originals = (pair.sample_a_id == pair.source_a_id, pair.sample_b_id == pair.source_b_id)
        if pair.label == 0 and not all(originals):
            raise ValueError(f"Negative pair must use originals: {pair.pair_id}")
        if pair.label == 1 and (sum(originals) != 1 or pair.problem_a_id != pair.problem_b_id):
            raise ValueError(f"Positive pair must link one original and its variant: {pair.pair_id}")


def write_snapshot(
    stage: Path, pairs: tuple[PairRecord, ...], sources: Mapping[str, FrozenSource],
    *, provenance: Mapping,
) -> None:
    validate_snapshot(pairs, sources)
    pairs = tuple(sorted(pairs, key=lambda pair: pair.pair_id))
    write_csv(stage / "pair_index.csv", PAIR_COLUMNS, map(pair_row, pairs))
    for split in PairSplit:
        write_csv(stage / f"splits/{split.value}.csv", ("pair_id",), (
            {"pair_id": pair.pair_id} for pair in pairs if pair.split == split
        ))
    source_rows = []
    for sample_id, source in sorted(sources.items()):
        payload = source.text.encode("utf-8")
        digest = sha256(payload)
        relative = f"sources/{digest}.cpp"
        path = stage / relative
        path.parent.mkdir(exist_ok=True)
        if not path.exists():
            path.write_bytes(payload)
        source_rows.append({
            "sample_id": sample_id, "source_id": source.source_id, "problem_id": source.problem_id,
            "split": source.split.value, "path": relative, "sha256": digest,
        })
    write_csv(stage / "sources.csv", SOURCE_COLUMNS, source_rows)
    write_json(stage / "manifest.json", {
        "schema_version": 1, "status": "PASS", "pair_count": len(pairs),
        "indexes_sha256": {name: sha256((stage / name).read_bytes()) for name in INDEX_FILES},
        "provenance": provenance,
    })


def load_snapshot(root: Path) -> FrozenPairs:
    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Frozen pair manifest not found: {manifest_path}. Run src.data.freeze_pairs first.")
    manifest_data = manifest_path.read_bytes()
    manifest = json.loads(manifest_data)
    if manifest.get("schema_version") != 1 or manifest.get("status") != "PASS":
        raise ValueError("The dataset must have a supported PASS manifest")
    index_data = {name: (root / name).read_bytes() for name in INDEX_FILES}
    for name, data in index_data.items():
        if sha256(data) != manifest["indexes_sha256"].get(name):
            raise ValueError(f"Frozen index has changed: {name}")
    pairs = tuple(
        PairRecord(**{
            **row, "label": int(row["label"]), "pair_type": PairType(row["pair_type"]),
            "split": PairSplit(row["split"]),
            "created_seed": int(row["created_seed"]) if row["created_seed"] else None,
        })
        for row in _rows(index_data["pair_index.csv"], PAIR_COLUMNS, "pair_index.csv")
    )
    if len(pairs) != manifest["pair_count"]:
        raise ValueError("Frozen pair count disagrees with the manifest")
    for split in PairSplit:
        name = f"splits/{split.value}.csv"
        ids = [row["pair_id"] for row in _rows(index_data[name], ("pair_id",), name)]
        if ids != [pair.pair_id for pair in pairs if pair.split == split]:
            raise ValueError(f"Split index disagrees with pair_index.csv: {name}")

    sources: dict[str, FrozenSource] = {}
    loaded_text: dict[str, str] = {}
    source_root = root.resolve()
    for row in _rows(index_data["sources.csv"], SOURCE_COLUMNS, "sources.csv"):
        sample_id, digest = row["sample_id"], row["sha256"]
        relative = f"sources/{digest}.cpp"
        if sample_id in sources or row["path"] != relative or len(digest) != 64 or any(
            char not in "0123456789abcdef" for char in digest
        ):
            raise ValueError(f"Invalid frozen source record: {sample_id}")
        if digest not in loaded_text:
            path = (root / relative).resolve()
            if not path.is_relative_to(source_root):
                raise ValueError(f"Source path escapes the frozen dataset: {relative}")
            payload = path.read_bytes()
            if sha256(payload) != digest:
                raise ValueError(f"Frozen source has changed: {sample_id}")
            loaded_text[digest] = payload.decode("utf-8")
        sources[sample_id] = FrozenSource(
            row["source_id"], row["problem_id"], PairSplit(row["split"]), loaded_text[digest],
        )
    validate_snapshot(pairs, sources)
    return FrozenPairs(pairs, sources, sha256(manifest_data))
