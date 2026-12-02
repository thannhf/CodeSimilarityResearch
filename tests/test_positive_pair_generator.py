
import hashlib
from types import SimpleNamespace

import pytest

from src.data.canonical_metadata import (
    CANONICAL_SCHEMA_VERSION,
    CanonicalSampleMetadata,
)
from src.data.positive_pair_generator import PositivePairGenerator


def make_original(
    sample_id="original_001",
    problem_id="1",
    split="train",
    source_id=None,
    language="CPP",
):
    return SimpleNamespace(
        sample_id=sample_id,
        source_id=source_id or f"lineage_{sample_id}",
        problem_id=problem_id,
        split=split,
        language=language,
        source_text="int main() {}",
        source_path="source/1/1001.txt",
    )


def make_variant(
    variant_id="variant_001",
    original_sample_id="original_001",
    problem_id="1",
    split="train",
    validation_status="PASS",
    transformation_type="formatting",
    generation_seed=42,
    language="CPP",
):
    return SimpleNamespace(
        variant_id=variant_id,
        original_sample_id=original_sample_id,
        problem_id=problem_id,
        split=split,
        language=language,
        validation_status=validation_status,
        transformation_type=transformation_type,
        generation_seed=generation_seed,
    )


def test_generates_positive_pair():
    generator = PositivePairGenerator()

    result = generator.generate(
        [make_original()],
        [make_variant()],
    )

    assert result.pairs_generated == 1

    pair = result.pairs[0]

    assert pair.label == 1
    assert pair.pair_type.value == "positive"
    assert pair.sample_a_id == "original_001"
    assert pair.sample_b_id == "variant_001"
    assert pair.source_a_id == pair.source_b_id == "lineage_original_001"
    assert pair.problem_a_id == pair.problem_b_id == "1"
    assert pair.split.value == "train"


@pytest.mark.parametrize(
    ("original_language", "variant_language"),
    [
        ("c", "C"),
        ("cpp", "CPP"),
        ("CXX", "C++"),
    ],
)
def test_normalizes_language_aliases(original_language, variant_language):
    result = PositivePairGenerator().generate(
        [make_original(language=original_language)],
        [make_variant(language=variant_language)],
    )

    assert result.pairs_generated == 1


@pytest.mark.parametrize(
    ("original_language", "variant_language", "expected_code"),
    [
        (None, "CPP", "ORIGINAL_MISSING_LANGUAGE"),
        ("CPP", None, "VARIANT_MISSING_LANGUAGE"),
        (17, "CPP", "ORIGINAL_INVALID_LANGUAGE"),
        ("CPP", 17, "VARIANT_INVALID_LANGUAGE"),
        ("Java", "CPP", "ORIGINAL_UNSUPPORTED_LANGUAGE"),
        ("CPP", "Java", "VARIANT_UNSUPPORTED_LANGUAGE"),
        ("C", "CPP", "LANGUAGE_MISMATCH"),
    ],
)
def test_rejects_missing_invalid_unsupported_and_mismatched_languages(
    original_language,
    variant_language,
    expected_code,
):
    result = PositivePairGenerator().generate(
        [make_original(language=original_language)],
        [make_variant(language=variant_language)],
    )

    assert result.pairs_generated == 0
    assert result.variants_rejected == 1
    assert result.rejections[0].code == expected_code


def test_uses_language_from_explicit_canonical_variant_metadata():
    original = make_original()
    variant = make_variant(language=None)
    canonical_variant = CanonicalSampleMetadata.from_mapping(
        {
            "sample_id": variant.variant_id,
            "problem_id": variant.problem_id,
            "source_id": original.source_id,
            "original_sample_id": original.sample_id,
            "language": "CPP",
            "split": variant.split,
            "source_path": "variants/1/variant_001.txt",
            "status": "success",
            "sha256": hashlib.sha256(b"variant").hexdigest(),
            "schema_version": CANONICAL_SCHEMA_VERSION,
        }
    )

    result = PositivePairGenerator().generate(
        [original],
        [variant],
        canonical_variant_metadata={
            variant.variant_id: canonical_variant,
        },
    )

    assert result.pairs_generated == 1


def test_generation_method_contains_transformation_type():
    result = PositivePairGenerator().generate(
        [make_original()],
        [make_variant(transformation_type="comments")],
    )

    assert result.pairs[0].generation_method == "transformation:comments"


def test_pair_seed_is_inherited_from_variant():
    result = PositivePairGenerator().generate(
        [make_original()],
        [make_variant(generation_seed=1234)],
    )

    assert result.pairs[0].created_seed == 1234


def test_rejects_variant_that_did_not_pass_validation():
    result = PositivePairGenerator().generate(
        [make_original()],
        [make_variant(validation_status="FAIL")],
    )

    assert result.pairs_generated == 0
    assert result.variants_rejected == 1
    assert "not PASS" in result.rejections[0].reason


def test_rejects_variant_without_original():
    result = PositivePairGenerator().generate(
        [],
        [make_variant()],
    )

    assert result.pairs_generated == 0
    assert result.variants_rejected == 1
    assert "missing" in result.rejections[0].reason


def test_rejects_original_without_explicit_source_lineage():
    original = make_original(source_id=None)
    original.source_id = None

    result = PositivePairGenerator().generate(
        [original],
        [make_variant()],
    )

    assert result.pairs_generated == 0
    assert "source_id" in result.rejections[0].reason


def test_rejects_source_id_conflated_with_original_sample_id():
    result = PositivePairGenerator().generate(
        [make_original(source_id="original_001")],
        [make_variant()],
    )

    assert result.pairs_generated == 0
    assert "distinct" in result.rejections[0].reason


def test_rejects_problem_id_mismatch():
    result = PositivePairGenerator().generate(
        [make_original(problem_id="1")],
        [make_variant(problem_id="2")],
    )

    assert result.pairs_generated == 0
    assert "problem ID" in result.rejections[0].reason


def test_rejects_split_mismatch():
    result = PositivePairGenerator().generate(
        [make_original(split="train")],
        [make_variant(split="test")],
    )

    assert result.pairs_generated == 0
    assert "split" in result.rejections[0].reason


def test_duplicate_variant_pair_is_rejected():
    variants = [
        make_variant(),
        make_variant(),
    ]

    result = PositivePairGenerator().generate(
        [make_original()],
        variants,
    )

    assert result.pairs_generated == 1
    assert result.variants_rejected == 1
    assert "Duplicate" in result.rejections[0].reason


def test_pair_id_is_deterministic():
    generator = PositivePairGenerator()

    first = generator.create_pair_id(
        "original_001",
        "variant_001",
    )

    second = generator.create_pair_id(
        "variant_001",
        "original_001",
    )

    assert first == second


def test_pair_id_differs_for_different_sample_pairs():
    generator = PositivePairGenerator()

    first = generator.create_pair_id(
        "original_001",
        "variant_001",
    )

    second = generator.create_pair_id(
        "original_001",
        "variant_002",
    )

    assert first != second


def test_empty_inputs_return_empty_result():
    result = PositivePairGenerator().generate([], [])

    assert result.pairs_generated == 0
    assert result.variants_seen == 0
    assert result.variants_eligible == 0
    assert result.variants_rejected == 0


def test_tracks_generation_counts():
    variants = [
        make_variant(variant_id="variant_001"),
        make_variant(
            variant_id="variant_002",
            validation_status="FAIL",
        ),
        make_variant(
            variant_id="variant_003",
            original_sample_id="missing_original",
        ),
    ]

    result = PositivePairGenerator().generate(
        [make_original()],
        variants,
    )

    assert result.variants_seen == 3
    assert result.variants_eligible == 1
    assert result.variants_rejected == 2
    assert result.pairs_generated == 1
