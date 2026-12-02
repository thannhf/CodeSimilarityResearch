
import csv
import hashlib
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.data.negative_pair_generator import NegativePairGenerator
from src.data.canonical_metadata import CANONICAL_SCHEMA_VERSION
from src.data.negative_pair_metadata_adapter import (
    load_negative_pair_metadata,
)
from src.data.variant_registry import VARIANT_REGISTRY_COLUMNS


def audited_groups(*samples):
    """Explicitly audited samples with no known duplicate group."""
    return {
        sample.sample_id: None
        for sample in samples
    }


def make_sample(
    sample_id,
    problem_id,
    split="train",
    source_id=None,
    language="CPP",
    original_sample_id=None,
):
    source_text = f"code for {sample_id}"
    return SimpleNamespace(
        sample_id=sample_id,
        problem_id=str(problem_id),
        split=split,
        source_id=source_id or sample_id,
        original_sample_id=original_sample_id,
        language=language,
        source_path=f"sources/{problem_id}/{sample_id}.cpp",
        status="success",
        sha256=hashlib.sha256(source_text.encode("utf-8")).hexdigest(),
        schema_version=CANONICAL_SCHEMA_VERSION,
        source_text=source_text,
    )


def test_generates_valid_negative_pair():
    screener = Mock(return_value=True)
    generator = NegativePairGenerator(screener)

    anchor = make_sample("sample_001", "1")
    candidate = make_sample("sample_002", "2")

    result = generator.generate(
        anchor,
        [candidate],
        seed=42,
        duplicate_groups=audited_groups(anchor, candidate),
    )

    assert result.pairs_generated == 1

    pair = result.pairs[0]

    assert pair.label == 0
    assert pair.pair_type.value == "negative"
    assert pair.problem_a_id != pair.problem_b_id
    assert pair.source_a_id != pair.source_b_id
    assert pair.split.value == "train"
    assert pair.created_seed == 42


def test_rejects_same_problem_candidate():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")
    candidate = make_sample("b", "1")

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
    )

    assert result.pairs_generated == 0
    assert "Same-problem" in result.rejections[0].reason


def test_rejects_shared_lineage():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("original", "1", source_id="lineage")
    candidate = make_sample("variant", "2", source_id="lineage")

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
    )

    assert result.pairs_generated == 0
    assert "Shared source lineage" in result.rejections[0].reason


def test_rejects_cross_split_candidate():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1", split="train")
    candidate = make_sample("b", "2", split="test")

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
    )

    assert result.pairs_generated == 0
    assert "Cross-split" in result.rejections[0].reason


def test_rejects_known_duplicate_group():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")
    candidate = make_sample("b", "2")

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups={
            "a": "dup_001",
            "b": "dup_001",
        },
    )

    assert result.pairs_generated == 0
    assert "duplicate group" in result.rejections[0].reason.lower()


def test_rejects_similarity_screening_failure():
    generator = NegativePairGenerator(Mock(return_value=False))

    anchor = make_sample("a", "1")
    candidate = make_sample("b", "2")

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
    )

    assert result.pairs_generated == 0
    assert "similarity screening" in result.rejections[0].reason.lower()


def test_screener_exception_is_isolated():
    screener = Mock(side_effect=RuntimeError("screening crashed"))
    generator = NegativePairGenerator(screener)

    anchor = make_sample("a", "1")
    candidates = [
        make_sample("b", "2"),
        make_sample("c", "3"),
    ]

    result = generator.generate(
        anchor,
        candidates,
        duplicate_groups=audited_groups(anchor, *candidates),
    )

    assert result.pairs_generated == 0
    assert result.candidates_seen == 2
    assert result.candidates_rejected == 2
    assert all(
        "screening error" in rejection.reason.lower()
        for rejection in result.rejections
    )


def test_accepts_multiple_candidates_from_different_problems():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")
    candidates = [
        make_sample("b", "2"),
        make_sample("c", "3"),
        make_sample("d", "4"),
    ]

    result = generator.generate(
        anchor,
        candidates,
        seed=7,
        duplicate_groups=audited_groups(anchor, *candidates),
    )

    assert result.pairs_generated == 3
    assert result.candidates_eligible == 3
    assert len({pair.pair_id for pair in result.pairs}) == 3


def test_pair_ids_are_order_independent():
    generator = NegativePairGenerator(Mock(return_value=True))

    assert generator.create_pair_id("a", "b") == generator.create_pair_id("b", "a")


def test_duplicate_candidate_rejected():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")
    candidate_1 = make_sample("b", "2")
    candidate_2 = make_sample("b", "2")

    result = generator.generate(
        anchor,
        [candidate_1, candidate_2],
        duplicate_groups=audited_groups(anchor, candidate_1, candidate_2),
    )

    assert result.pairs_generated == 1
    assert result.candidates_rejected == 1
    assert "Duplicate pair" in result.rejections[-1].reason


def test_rejects_self_pair():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")
    candidate = make_sample("a", "1")

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
    )

    assert result.pairs_generated == 0
    assert "Self-pair" in result.rejections[0].reason


def test_empty_candidates():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")

    result = generator.generate(
        anchor,
        [],
        duplicate_groups=audited_groups(anchor),
    )

    assert result.pairs_generated == 0
    assert result.candidates_seen == 0
    assert result.candidates_rejected == 0


# =========================
# Adversarial metadata
# =========================

def test_missing_problem_id_rejected():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")
    del anchor.problem_id

    candidate = make_sample("b", "2")

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
    )

    assert result.pairs_generated == 0
    assert result.candidates_rejected == 1
    assert "problem_id" in result.rejections[0].reason.lower()


def test_missing_source_id_rejected():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")
    del anchor.source_id

    candidate = make_sample("b", "2")

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
    )

    assert result.pairs_generated == 0
    assert "source_id" in result.rejections[0].reason.lower()


def test_variant_with_missing_original_is_rejected():
    generator = NegativePairGenerator(Mock(return_value=True))
    anchor = make_sample("anchor", "1")
    candidate = make_sample(
        "variant_001",
        "2",
        source_id="lineage_2",
        original_sample_id="missing_original",
    )

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
    )

    assert result.pairs_generated == 0
    assert result.candidates_rejected == 1
    assert "Missing original" in result.rejections[0].reason


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("language", "C"),
        ("split", "validation"),
    ],
)
def test_variant_metadata_must_match_original(field, value):
    generator = NegativePairGenerator(Mock(return_value=True))
    anchor = make_sample("anchor", "1")
    original = make_sample("original_2", "2", source_id="lineage_2")
    variant_values = vars(
        make_sample(
            "original_2_v001",
            "2",
            source_id=original.source_id,
            original_sample_id=original.sample_id,
        )
    )
    variant_values[field] = value
    variant = SimpleNamespace(**variant_values)

    result = generator.generate(
        anchor,
        [variant],
        duplicate_groups=audited_groups(anchor, variant),
        metadata_context=[original],
    )

    assert result.pairs_generated == 0
    assert result.candidates_rejected == 1
    assert "does not preserve" in result.rejections[0].reason


def test_variant_generates_only_with_valid_original_context():
    generator = NegativePairGenerator(Mock(return_value=True))
    anchor = make_sample("anchor", "1")
    original = make_sample("original_2", "2", source_id="lineage_2")
    variant = make_sample(
        "original_2_v001",
        "2",
        source_id=original.source_id,
        original_sample_id=original.sample_id,
    )

    result = generator.generate(
        anchor,
        [variant],
        duplicate_groups=audited_groups(anchor, variant),
        metadata_context=[original],
    )

    assert result.pairs_generated == 1
    assert result.pairs[0].source_b_id == original.source_id


def test_loads_canonical_originals_and_registry_variants(tmp_path):
    root = tmp_path / "source-root"
    original = make_sample("original_2", "2", source_id="lineage_2")
    original_path = root / original.source_path
    original_path.parent.mkdir(parents=True)
    original_path.write_text(original.source_text, encoding="utf-8")

    variant_path = root / "variants" / "2" / "original_2_v001.txt"
    variant_path.parent.mkdir(parents=True)
    variant_text = "transformed source"
    variant_path.write_text(variant_text, encoding="utf-8")
    registry_path = tmp_path / "variant_registry.csv"
    registry_row = {
        "variant_id": "original_2_v001",
        "original_sample_id": original.sample_id,
        "problem_id": original.problem_id,
        "split": original.split,
        "variant_index": "1",
        "transformation_type": "whitespace",
        "generation_seed": "42",
        "validator_version": "v1",
        "validation_status": "PASS",
        "source_path": str(variant_path),
        "original_source_path": str(original_path),
        "source_hash": hashlib.sha256(
            variant_text.encode("utf-8")
        ).hexdigest(),
        "created_at": "2026-01-02T03:04:05Z",
    }
    with registry_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=VARIANT_REGISTRY_COLUMNS)
        writer.writeheader()
        writer.writerow(registry_row)

    records = load_negative_pair_metadata(
        [vars(original)],
        variant_registry_path=registry_path,
        source_root=root,
    )

    assert records["original_2_v001"].source_id == original.source_id
    assert records["original_2_v001"].original_sample_id == "original_2"
    assert records["original_2_v001"].language == original.language


def test_normalizes_canonical_language_and_split_before_pairing():
    generator = NegativePairGenerator(Mock(return_value=True))
    anchor = make_sample("anchor", "1")
    candidate = make_sample("candidate", "2")
    anchor.language = " c++ "
    candidate.language = "CPP"
    anchor.split = " Train "
    candidate.split = "train"

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
    )

    assert result.pairs_generated == 1
    assert result.pairs[0].split.value == "train"


def test_invalid_split_rejected():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")
    candidate = make_sample("b", "2", split="invalid_split")

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
    )

    assert result.pairs_generated == 0
    assert "split" in result.rejections[0].reason.lower()


def test_missing_language_rejected():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")
    candidate = make_sample("b", "2")
    del candidate.language

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
    )

    assert result.pairs_generated == 0
    assert "language" in result.rejections[0].reason.lower()


def test_cross_language_candidate_rejected():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")
    candidate = make_sample("b", "2")
    candidate.language = "C"

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups=audited_groups(anchor, candidate),
    )

    assert result.pairs_generated == 0
    assert "cross-language" in result.rejections[0].reason.lower()


def test_missing_duplicate_group_audit_rejected():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")
    candidate = make_sample("b", "2")

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups=None,
    )

    assert result.pairs_generated == 0
    assert result.candidates_rejected == 1
    assert "duplicate-group" in result.rejections[0].reason.lower()


def test_missing_candidate_duplicate_audit_rejected():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")
    candidate = make_sample("b", "2")

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups={"a": None},
    )

    assert result.pairs_generated == 0
    assert result.candidates_rejected == 1
    assert "audit is incomplete" in result.rejections[0].reason.lower()


def test_missing_anchor_duplicate_audit_rejected():
    generator = NegativePairGenerator(Mock(return_value=True))

    anchor = make_sample("a", "1")
    candidate = make_sample("b", "2")

    result = generator.generate(
        anchor,
        [candidate],
        duplicate_groups={"b": None},
    )

    assert result.pairs_generated == 0
    assert result.candidates_rejected == 1
    assert "anchor duplicate-group audit" in result.rejections[0].reason.lower()
