from __future__ import annotations

import csv
import hashlib
import io
from collections.abc import Iterable

from src.data.pair_models import PairRecord


FINAL_DATASET_CONTRACT_VERSION = "final-pair-dataset/1.0.0"
PAIR_EXPORT_FIELDS = (
    "pair_id",
    "sample_a_id",
    "sample_b_id",
    "label",
    "pair_type",
    "split",
    "language",
    "source_a_id",
    "source_b_id",
    "problem_a_id",
    "problem_b_id",
    "generation_method",
    "created_seed",
)


def serialize_pairs(pairs: Iterable[PairRecord]) -> bytes:
    pair_list = tuple(pairs)
    if any(not isinstance(pair, PairRecord) for pair in pair_list):
        raise TypeError("pairs must contain only PairRecord instances.")

    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(
        buffer,
        fieldnames=PAIR_EXPORT_FIELDS,
        extrasaction="raise",
        lineterminator="\n",
    )
    writer.writeheader()
    for pair in pair_list:
        if pair.language is None:
            raise ValueError(
                f"Pair {pair.pair_id} is missing language metadata."
            )
        writer.writerow(
            {
                "pair_id": pair.pair_id,
                "sample_a_id": pair.sample_a_id,
                "sample_b_id": pair.sample_b_id,
                "label": pair.label,
                "pair_type": pair.pair_type.value,
                "split": pair.split.value,
                "language": pair.language,
                "source_a_id": pair.source_a_id,
                "source_b_id": pair.source_b_id,
                "problem_a_id": pair.problem_a_id,
                "problem_b_id": pair.problem_b_id,
                "generation_method": pair.generation_method,
                "created_seed": (
                    "" if pair.created_seed is None else pair.created_seed
                ),
            }
        )
    return buffer.getvalue().encode("utf-8")


def dataset_payload_fingerprint(pairs: Iterable[PairRecord]) -> str:
    return hashlib.sha256(serialize_pairs(pairs)).hexdigest()
