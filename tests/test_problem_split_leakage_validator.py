import hashlib

from src.data.canonical_metadata import CANONICAL_SCHEMA_VERSION
from src.data.final_dataset_validation_config import (
    FinalDatasetValidationConfig,
)
from src.data.final_dataset_validation_models import (
    FinalDatasetValidationStatus,
)
from src.data.final_dataset_validator import FinalDatasetValidator
from src.data.pair_models import PairRecord, PairSplit, PairType
from src.data.problem_split_leakage_validator import (
    ProblemSplitLeakageValidator,
)


def canonical_row(
    sample_id,
    problem_id,
    source_id,
    *,
    original_sample_id=None,
    split="train",
):
    return {
        "sample_id": sample_id,
        "problem_id": problem_id,
        "source_id": source_id,
        "original_sample_id": original_sample_id,
        "language": "CPP",
        "split": split,
        "source_path": f"sources/{sample_id}.cpp",
        "status": "success",
        "sha256": hashlib.sha256(sample_id.encode()).hexdigest(),
        "schema_version": CANONICAL_SCHEMA_VERSION,
    }


def negative_pair(
    pair_id,
    sample_a,
    sample_b,
    problem_a,
    problem_b,
    split=PairSplit.TRAIN,
):
    return PairRecord.create_canonical(
        pair_id=pair_id,
        sample_a_id=sample_a,
        sample_b_id=sample_b,
        label=0,
        pair_type=PairType.NEGATIVE,
        split=split,
        language="CPP",
        source_a_id=f"lineage-{problem_a}",
        source_b_id=f"lineage-{problem_b}",
        problem_a_id=problem_a,
        problem_b_id=problem_b,
        generation_method="original",
    )


def test_problem_split_mapping_comes_from_original_metadata():
    metadata = (
        canonical_row("one", "problem-one", "lineage-one"),
        canonical_row(
            "two",
            "problem-two",
            "lineage-two",
            split="validation",
        ),
    )

    mapping = ProblemSplitLeakageValidator.build_problem_split_mapping(
        metadata
    )

    assert mapping == {
        "problem-one": "train",
        "problem-two": "validation",
    }


def test_original_problem_cannot_be_assigned_to_multiple_splits():
    metadata = (
        canonical_row(
            "one-train",
            "problem-one",
            "lineage-problem-one",
        ),
        canonical_row(
            "one-test",
            "problem-one",
            "lineage-problem-one",
            split="test",
        ),
        canonical_row(
            "two-train",
            "problem-two",
            "lineage-problem-two",
        ),
    )
    pair = negative_pair(
        "pair-one",
        "one-train",
        "two-train",
        "problem-one",
        "problem-two",
    )

    report = FinalDatasetValidator(
        FinalDatasetValidationConfig(require_both_labels=False)
    ).validate((pair,), canonical_metadata=metadata)

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert "PROBLEM_SPLIT_LEAKAGE" in {
        issue.code for issue in report.issues
    }


def test_variant_must_inherit_original_problem_split():
    original = canonical_row("original", "problem-one", "lineage-one")
    variant = canonical_row(
        "variant",
        "problem-one",
        "lineage-one",
        original_sample_id="original",
        split="validation",
    )

    issues = ProblemSplitLeakageValidator.validate(
        (),
        (original, variant),
    )

    assert len(issues) == 1
    assert issues[0].code == "CANONICAL_METADATA_INVALID"
    assert "split" in issues[0].message


def test_cross_problem_negative_is_valid_when_both_problems_share_split():
    metadata = (
        canonical_row("one", "problem-one", "lineage-problem-one"),
        canonical_row("two", "problem-two", "lineage-problem-two"),
    )
    pair = negative_pair(
        "pair-one",
        "one",
        "two",
        "problem-one",
        "problem-two",
    )

    report = FinalDatasetValidator(
        FinalDatasetValidationConfig(require_both_labels=False)
    ).validate((pair,), canonical_metadata=metadata)

    assert report.status == FinalDatasetValidationStatus.PASS
    assert report.issues == ()


def test_final_pairs_cannot_place_one_problem_in_multiple_splits():
    metadata = (
        canonical_row(
            "one-train",
            "problem-one",
            "lineage-problem-one",
        ),
        canonical_row(
            "one-test",
            "problem-one",
            "lineage-problem-one",
        ),
        canonical_row(
            "two-train",
            "problem-two",
            "lineage-problem-two",
        ),
        canonical_row(
            "three-test",
            "problem-three",
            "lineage-problem-three",
            split="test",
        ),
    )
    train_pair = negative_pair(
        "pair-train",
        "one-train",
        "two-train",
        "problem-one",
        "problem-two",
    )
    test_pair = negative_pair(
        "pair-test",
        "one-test",
        "three-test",
        "problem-one",
        "problem-three",
        split=PairSplit.TEST,
    )

    report = FinalDatasetValidator(
        FinalDatasetValidationConfig(require_both_labels=False)
    ).validate((train_pair, test_pair), canonical_metadata=metadata)

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert "PROBLEM_SPLIT_LEAKAGE" in {
        issue.code for issue in report.issues
    }


def test_missing_canonical_metadata_fails_closed():
    pair = negative_pair(
        "pair-one",
        "one",
        "two",
        "problem-one",
        "problem-two",
    )

    report = FinalDatasetValidator(
        FinalDatasetValidationConfig(require_both_labels=False)
    ).validate((pair,))

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert "PROBLEM_SPLIT_METADATA_MISSING" in {
        issue.code for issue in report.issues
    }
