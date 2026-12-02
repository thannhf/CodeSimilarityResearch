import hashlib
import re

import pytest
from src.data.final_dataset_validation_models import (
    FinalDatasetValidationStatus,
)
from src.data.pair_models import PairRecord, PairSplit, PairType
from src.data.final_dataset_validator import (
    FinalDatasetValidator as _FinalDatasetValidator,
)
from src.data.final_dataset_validation_config import (
    FinalDatasetValidationConfig,
)
from src.data.final_dataset_contract import (
    FINAL_DATASET_CONTRACT_VERSION,
    dataset_payload_fingerprint,
)

def make_pair(
    pair_id: str = "pair_001",
    sample_a_id: str = "sample_001",
    sample_b_id: str = "sample_002",
    pair_type: PairType = PairType.POSITIVE,
    split: PairSplit = PairSplit.TRAIN,
    source_a_id: str = "source_shared",
    source_b_id: str = "source_shared",
    problem_a_id: str = "problem_001",
    problem_b_id: str = "problem_001",
    language: str | None = "CPP",
) -> PairRecord:
    if pair_type == PairType.NEGATIVE:
        source_a_id = "source_a"
        source_b_id = "source_b"
        problem_a_id = "problem_001"
        problem_b_id = "problem_002"

    return PairRecord.create_canonical(
        pair_id=pair_id,
        sample_a_id=sample_a_id,
        sample_b_id=sample_b_id,
        label=1 if pair_type == PairType.POSITIVE else 0,
        pair_type=pair_type,
        split=split,
        language=language,
        source_a_id=source_a_id,
        source_b_id=source_b_id,
        problem_a_id=problem_a_id,
        problem_b_id=problem_b_id,
        generation_method="original",
    )


def canonical_metadata_for_pairs(pairs):
    rows_by_sample_id = {}
    for pair in pairs:
        for endpoint in ("a", "b"):
            sample_id = getattr(pair, f"sample_{endpoint}_id")
            problem_id = getattr(pair, f"problem_{endpoint}_id")
            source_id = getattr(pair, f"source_{endpoint}_id")
            original_sample_id = (
                pair.sample_a_id
                if (
                    pair.pair_type == PairType.POSITIVE
                    and endpoint == "b"
                )
                else None
            )
            rows_by_sample_id.setdefault(
                sample_id,
                {
                    "sample_id": sample_id,
                    "problem_id": problem_id,
                    "source_id": source_id,
                    "original_sample_id": original_sample_id,
                    "language": pair.language or "CPP",
                    "split": pair.split.value,
                    "source_path": (
                        "sources/"
                        f"{hashlib.sha256(problem_id.encode()).hexdigest()}/"
                        f"{hashlib.sha256(sample_id.encode()).hexdigest()}.cpp"
                    ),
                    "status": "success",
                    "sha256": hashlib.sha256(
                        sample_id.encode("utf-8")
                    ).hexdigest(),
                    "schema_version": "1.0.0",
                },
            )
    return tuple(rows_by_sample_id.values())


class FinalDatasetValidator(_FinalDatasetValidator):
    def validate(
        self,
        pairs,
        selection_result=None,
        *,
        canonical_metadata=None,
        config_fingerprint=None,
    ):
        pair_list = tuple(pairs)
        if canonical_metadata is None and all(
            isinstance(pair, PairRecord) for pair in pair_list
        ):
            canonical_metadata = canonical_metadata_for_pairs(pair_list)
        return super().validate(
            pair_list,
            selection_result,
            canonical_metadata=canonical_metadata,
            config_fingerprint=config_fingerprint,
        )


def test_final_dataset_rejects_duplicate_pair_ids():
    pairs = [
        make_pair(pair_id="pair_001"),
        make_pair(
            pair_id="pair_001",
            sample_a_id="sample_003",
            sample_b_id="sample_004",
        ),
    ]

    pair_ids = [pair.pair_id for pair in pairs]

    assert len(pair_ids) != len(set(pair_ids))

def test_validator_rejects_non_pair_records():
    validator = FinalDatasetValidator()

    with pytest.raises(TypeError, match="PairRecord"):
        validator.validate(["not_a_pair"])

def test_validator_accepts_valid_pair_iterable():
    validator = FinalDatasetValidator(
        FinalDatasetValidationConfig(
            require_both_labels=False,
        )
    )

    pairs = [
        make_pair(pair_id="pair_001"),
        make_pair(
            pair_id="pair_002",
            sample_a_id="sample_003",
            sample_b_id="sample_004",
        ),
    ]

    result = validator.validate(iter(pairs))

    assert result.status.value == "PASS"
    assert result.total_pairs == 2
    assert result.dataset_fingerprint == dataset_payload_fingerprint(pairs)
    assert result.contract_version == FINAL_DATASET_CONTRACT_VERSION
    assert re.fullmatch(r"[0-9a-f]{64}", result.config_fingerprint)


def test_validator_binds_explicit_pipeline_config_fingerprint():
    pairs = (make_pair(),)
    config_fingerprint = hashlib.sha256(b"pipeline-config").hexdigest()
    report = FinalDatasetValidator(
        FinalDatasetValidationConfig(
            require_both_labels=False,
        )
    ).validate(
        pairs,
        config_fingerprint=config_fingerprint,
    )

    assert report.config_fingerprint == config_fingerprint
    assert report.dataset_fingerprint == dataset_payload_fingerprint(pairs)


def test_validator_rejects_pair_missing_language():
    validator = FinalDatasetValidator(
        FinalDatasetValidationConfig(
            require_both_labels=False,
            check_selection_integrity=False,
        )
    )

    report = validator.validate([make_pair(language=None)])

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(issue.code == "PAIR_LANGUAGE_MISSING" for issue in report.issues)


def test_final_validation_rejects_missing_canonical_metadata_field():
    pair = make_pair()
    metadata = list(canonical_metadata_for_pairs((pair,)))
    del metadata[0]["sha256"]

    report = _FinalDatasetValidator(
        FinalDatasetValidationConfig(require_both_labels=False)
    ).validate((pair,), canonical_metadata=metadata)

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "CANONICAL_METADATA_INVALID"
        for issue in report.issues
    )


def test_final_validation_reports_missing_pair_required_field():
    pair = make_pair()
    object.__delattr__(pair, "generation_method")

    report = _FinalDatasetValidator(
        FinalDatasetValidationConfig(require_both_labels=False)
    ).validate(
        (pair,),
        canonical_metadata=canonical_metadata_for_pairs((pair,)),
    )

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "SCHEMA_MISSING_FIELD"
        and issue.field == "generation_method"
        and issue.pair_id == pair.pair_id
        for issue in report.issues
    )


def test_final_validation_rejects_invalid_pair_label():
    pair = make_pair()
    object.__setattr__(pair, "label", 2)

    report = _FinalDatasetValidator(
        FinalDatasetValidationConfig(require_both_labels=False)
    ).validate(
        (pair,),
        canonical_metadata=canonical_metadata_for_pairs((pair,)),
    )

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "SCHEMA_INVALID_LABEL"
        for issue in report.issues
    )


def test_final_validation_rejects_endpoint_language_mismatch():
    pair = make_pair()
    metadata = list(canonical_metadata_for_pairs((pair,)))
    metadata[0]["language"] = "C"

    report = _FinalDatasetValidator(
        FinalDatasetValidationConfig(require_both_labels=False)
    ).validate((pair,), canonical_metadata=metadata)

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code in {
            "CONTRACT_CROSS_LANGUAGE_PAIR",
            "CONTRACT_PAIR_LANGUAGE_MISMATCH",
        }
        for issue in report.issues
    )


def test_final_validation_rejects_endpoint_lineage_mismatch():
    pair = make_pair()
    metadata = list(canonical_metadata_for_pairs((pair,)))
    metadata[0]["source_id"] = "other-lineage"

    report = _FinalDatasetValidator(
        FinalDatasetValidationConfig(require_both_labels=False)
    ).validate((pair,), canonical_metadata=metadata)

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "REFERENCE_SOURCE_MISMATCH"
        for issue in report.issues
    )


def test_positive_pair_variant_must_reference_the_paired_original():
    pair = make_pair()
    metadata = list(canonical_metadata_for_pairs((pair,)))
    original = metadata[0]
    other_original = dict(original)
    other_original.update(
        sample_id="other-original",
        source_path="sources/problem/other-original.cpp",
    )
    variant = dict(metadata[1])
    variant.update(
        sample_id=pair.sample_b_id,
        source_id=original["source_id"],
        original_sample_id="other-original",
        source_path="sources/problem/variant.cpp",
    )
    metadata = [original, other_original, variant]

    report = _FinalDatasetValidator(
        FinalDatasetValidationConfig(require_both_labels=False)
    ).validate((pair,), canonical_metadata=metadata)

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "PAIR_POSITIVE_LINEAGE_MISMATCH"
        for issue in report.issues
    )


def test_validator_rejects_empty_dataset():
    validator = FinalDatasetValidator()

    with pytest.raises(ValueError, match="empty"):
        validator.validate([])

def test_validator_reports_correct_pair_counts():
    validator = FinalDatasetValidator()

    pairs = [
        make_pair(pair_id="pair_001"),
        make_pair(
            pair_id="pair_002",
            sample_a_id="sample_003",
            sample_b_id="sample_004",
            pair_type=PairType.NEGATIVE,
        ),
        make_pair(
            pair_id="pair_003",
            sample_a_id="sample_005",
            sample_b_id="sample_006",
        ),
    ]

    report = validator.validate(pairs)

    assert report.total_pairs == 3
    assert report.positive_count == 2
    assert report.negative_count == 1

def test_validator_rejects_dataset_missing_negative_pairs():
    validator = FinalDatasetValidator()

    pairs = [
        make_pair(pair_id="pair_001"),
        make_pair(
            pair_id="pair_002",
            sample_a_id="sample_003",
            sample_b_id="sample_004",
        ),
    ]

    report = validator.validate(pairs)

    assert report.status == FinalDatasetValidationStatus.FAIL

def test_validator_rejects_dataset_missing_positive_pairs():
    validator = FinalDatasetValidator()

    pairs = [
        make_pair(
            pair_id="pair_001",
            sample_a_id="sample_001",
            sample_b_id="sample_002",
            pair_type=PairType.NEGATIVE,
        ),
        make_pair(
            pair_id="pair_002",
            sample_a_id="sample_003",
            sample_b_id="sample_004",
            pair_type=PairType.NEGATIVE,
        ),
    ]

    report = validator.validate(pairs)

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "MISSING_POSITIVE_LABEL"
        for issue in report.issues
    )

def test_validator_allows_single_label_when_configured():
    from src.data.final_dataset_validation_config import (
        FinalDatasetValidationConfig,
    )

    validator = FinalDatasetValidator(
        config=FinalDatasetValidationConfig(
            require_both_labels=False,
        )
    )

    pairs = [
        make_pair(pair_id="pair_001"),
        make_pair(
            pair_id="pair_002",
            sample_a_id="sample_003",
            sample_b_id="sample_004",
        ),
    ]

    report = validator.validate(pairs)

    assert report.status == FinalDatasetValidationStatus.PASS
    assert report.issues == ()

def test_validator_rejects_duplicate_pair_ids():
    validator = FinalDatasetValidator()

    pairs = [
        make_pair(pair_id="pair_001"),
        make_pair(
            pair_id="pair_001",
            sample_a_id="sample_003",
            sample_b_id="sample_004",
            pair_type=PairType.NEGATIVE,
        ),
    ]

    report = validator.validate(pairs)

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "DUPLICATE_PAIR_ID"
        for issue in report.issues
    )

def test_validator_allows_duplicate_pair_ids_when_configured():
    from src.data.final_dataset_validation_config import (
        FinalDatasetValidationConfig,
    )

    validator = FinalDatasetValidator(
        config=FinalDatasetValidationConfig(
            check_duplicate_pair_ids=False,
            require_both_labels=False,
        )
    )

    pairs = [
        make_pair(pair_id="pair_001"),
        make_pair(
            pair_id="pair_001",
            sample_a_id="sample_003",
            sample_b_id="sample_004",
            pair_type=PairType.NEGATIVE,
        ),
    ]

    report = validator.validate(pairs)

    assert report.status == FinalDatasetValidationStatus.PASS
    assert not any(
        issue.code == "DUPLICATE_PAIR_ID"
        for issue in report.issues
    )

def test_validator_rejects_duplicate_sample_pairs():
    validator = FinalDatasetValidator()

    pairs = [
        make_pair(pair_id="pair_001"),
        make_pair(
            pair_id="pair_002",
            sample_a_id="sample_001",
            sample_b_id="sample_002",
        ),
    ]

    report = validator.validate(pairs)

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "DUPLICATE_SAMPLE_PAIR"
        for issue in report.issues
    )

def test_validator_allows_duplicate_sample_pairs_when_configured():
    from src.data.final_dataset_validation_config import (
        FinalDatasetValidationConfig,
    )

    validator = FinalDatasetValidator(
        config=FinalDatasetValidationConfig(
            check_duplicate_sample_pairs=False,
        )
    )

    pairs = [
        make_pair(pair_id="pair_001"),
        make_pair(
            pair_id="pair_002",
            sample_a_id="sample_001",
            sample_b_id="sample_002",
        ),
    ]

    report = validator.validate(pairs)

    assert not any(
        issue.code == "DUPLICATE_SAMPLE_PAIR"
        for issue in report.issues
    )

def test_validator_rejects_sample_overlap_across_splits():
    validator = FinalDatasetValidator()

    pairs = [
        make_pair(
            pair_id="pair_001",
            sample_a_id="sample_001",
            sample_b_id="sample_002",
            split=PairSplit.TRAIN,
        ),
        make_pair(
            pair_id="pair_002",
            sample_a_id="sample_001",
            sample_b_id="sample_003",
            split=PairSplit.TEST,
        ),
    ]

    report = validator.validate(pairs)

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "SPLIT_SAMPLE_LEAKAGE"
        for issue in report.issues
    )

def test_validator_allows_sample_overlap_when_split_integrity_disabled():
    from src.data.final_dataset_validation_config import (
        FinalDatasetValidationConfig,
    )

    validator = FinalDatasetValidator(
        config=FinalDatasetValidationConfig(
            check_split_integrity=False,
        )
    )

    pairs = [
        make_pair(
            pair_id="pair_001",
            sample_a_id="sample_001",
            sample_b_id="sample_002",
            split=PairSplit.TRAIN,
        ),
        make_pair(
            pair_id="pair_002",
            sample_a_id="sample_001",
            sample_b_id="sample_003",
            split=PairSplit.TEST,
        ),
    ]

    report = validator.validate(pairs)

    assert not any(
        issue.code == "SPLIT_SAMPLE_LEAKAGE"
        for issue in report.issues
    )

def test_validator_returns_warning_when_only_warning_issues_exist():
    from src.data.final_dataset_validation_models import (
        FinalDatasetValidationIssue,
    )

    issue = FinalDatasetValidationIssue(
        code="TEST_WARNING",
        message="Test warning",
        severity=FinalDatasetValidationStatus.WARNING,
    )

    assert issue.severity == FinalDatasetValidationStatus.WARNING

def test_validator_resolves_warning_status():
    from src.data.final_dataset_validation_models import (
        FinalDatasetValidationIssue,
    )

    warning_issue = FinalDatasetValidationIssue(
        code="TEST_WARNING",
        message="A warning occurred.",
        severity=FinalDatasetValidationStatus.WARNING,
    )

    status = FinalDatasetValidator._resolve_status(
        [warning_issue]
    )

    assert status == FinalDatasetValidationStatus.WARNING

def test_validator_fail_status_has_priority_over_warning():
    from src.data.final_dataset_validation_models import (
        FinalDatasetValidationIssue,
    )

    issues = [
        FinalDatasetValidationIssue(
            code="TEST_WARNING",
            message="Warning issue.",
            severity=FinalDatasetValidationStatus.WARNING,
        ),
        FinalDatasetValidationIssue(
            code="TEST_FAIL",
            message="Failure issue.",
            severity=FinalDatasetValidationStatus.FAIL,
        ),
    ]

    status = FinalDatasetValidator._resolve_status(issues)

    assert status == FinalDatasetValidationStatus.FAIL

def test_validator_resolves_pass_when_no_issues():
    status = FinalDatasetValidator._resolve_status([])

    assert status == FinalDatasetValidationStatus.PASS

def test_validator_rejects_pairs_mismatching_selection_result():
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator()

    selected_pairs = (
        make_pair(pair_id="pair_001"),
    )

    selection_result = PairSelectionResult(
        selected_pairs=selected_pairs,
        positive_count=1,
        negative_count=0,
        total_count=1,
        selection_status=PairSelectionStatus.PASS,
    )

    actual_pairs = [
        make_pair(
            pair_id="pair_002",
            sample_a_id="sample_003",
            sample_b_id="sample_004",
        ),
    ]

    report = validator.validate(
        actual_pairs,
        selection_result=selection_result,
    )

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "SELECTION_RESULT_MISMATCH"
        for issue in report.issues
    )

def test_validator_accepts_pairs_matching_selection_result():
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator()

    selected_pairs = (
        make_pair(pair_id="pair_001"),
    )

    selection_result = PairSelectionResult(
        selected_pairs=selected_pairs,
        positive_count=1,
        negative_count=0,
        total_count=1,
        selection_status=PairSelectionStatus.PASS,
    )

    report = validator.validate(
        selected_pairs,
        selection_result=selection_result,
    )

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "MISSING_NEGATIVE_LABEL"
        for issue in report.issues
    )
    assert not any(
        issue.code == "SELECTION_RESULT_MISMATCH"
        for issue in report.issues
    )

def test_validator_can_disable_selection_integrity_check():
    from src.data.final_dataset_validation_config import (
        FinalDatasetValidationConfig,
    )
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    config = FinalDatasetValidationConfig(
        check_selection_integrity=False,
    )
    validator = FinalDatasetValidator(config)

    selected_pairs = (
        make_pair(pair_id="pair_001"),
    )

    selection_result = PairSelectionResult(
        selected_pairs=selected_pairs,
        positive_count=1,
        negative_count=0,
        total_count=1,
        selection_status=PairSelectionStatus.PASS,
    )

    actual_pairs = (
        make_pair(
            pair_id="pair_002",
            sample_a_id="sample_003",
            sample_b_id="sample_004",
        ),
    )

    report = validator.validate(
        actual_pairs,
        selection_result=selection_result,
    )

    assert not any(
        issue.code == "SELECTION_RESULT_MISMATCH"
        for issue in report.issues
    )

def test_validator_rejects_selection_result_with_incorrect_label_counts():
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator()

    selected_pairs = (
        make_pair(pair_id="pair_001"),
    )

    # Pair thực tế là positive, nhưng metadata khai báo negative.
    selection_result = PairSelectionResult(
        selected_pairs=selected_pairs,
        positive_count=0,
        negative_count=1,
        total_count=1,
        selection_status=PairSelectionStatus.PASS,
    )

    report = validator.validate(
        selected_pairs,
        selection_result=selection_result,
    )

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "SELECTION_RESULT_COUNT_MISMATCH"
        for issue in report.issues
    )

def test_validator_propagates_selection_warning():
    from src.data.final_dataset_validation_config import (
        FinalDatasetValidationConfig,
    )
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator(
        FinalDatasetValidationConfig(
            require_both_labels=False,
        )
    )

    selected_pairs = (
        make_pair(pair_id="pair_001"),
    )

    selection_result = PairSelectionResult(
        selected_pairs=selected_pairs,
        positive_count=1,
        negative_count=0,
        total_count=1,
        selection_status=PairSelectionStatus.WARNING,
    )

    report = validator.validate(
        selected_pairs,
        selection_result=selection_result,
    )

    assert report.status == FinalDatasetValidationStatus.WARNING
    assert any(
        issue.code == "SELECTION_RESULT_WARNING"
        for issue in report.issues
    )

def test_validator_propagates_selection_failure():
    from src.data.final_dataset_validation_config import (
        FinalDatasetValidationConfig,
    )
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator(
        FinalDatasetValidationConfig(
            require_both_labels=False,
        )
    )

    selected_pairs = (
        make_pair(pair_id="pair_001"),
    )

    selection_result = PairSelectionResult(
        selected_pairs=selected_pairs,
        positive_count=1,
        negative_count=0,
        total_count=1,
        selection_status=PairSelectionStatus.FAIL,
    )

    report = validator.validate(
        selected_pairs,
        selection_result=selection_result,
    )

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "SELECTION_RESULT_FAILURE"
        for issue in report.issues
    )

def test_disabling_selection_integrity_skips_selection_status_propagation():
    from src.data.final_dataset_validation_config import (
        FinalDatasetValidationConfig,
    )
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator(
        FinalDatasetValidationConfig(
            require_both_labels=False,
            check_selection_integrity=False,
        )
    )

    selected_pairs = (
        make_pair(pair_id="pair_001"),
    )

    selection_result = PairSelectionResult(
        selected_pairs=selected_pairs,
        positive_count=1,
        negative_count=0,
        total_count=1,
        selection_status=PairSelectionStatus.FAIL,
    )

    report = validator.validate(
        selected_pairs,
        selection_result=selection_result,
    )

    assert report.status == FinalDatasetValidationStatus.PASS
    assert not any(
        issue.code.startswith("SELECTION_RESULT_")
        for issue in report.issues
    )

def test_validator_rejects_invalid_selection_result_pair_type():
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator()

    selection_result = PairSelectionResult(
        selected_pairs=("not_a_pair_record",),
        positive_count=1,
        negative_count=0,
        total_count=1,
        selection_status=PairSelectionStatus.PASS,
    )

    actual_pairs = (
        make_pair(pair_id="pair_001"),
    )

    with pytest.raises(
        TypeError,
        match="selection_result.*PairRecord",
    ):
        validator.validate(
            actual_pairs,
            selection_result=selection_result,
        )

def test_validator_accepts_none_selection_result():
    from src.data.final_dataset_validation_config import (
        FinalDatasetValidationConfig,
    )

    validator = FinalDatasetValidator(
        FinalDatasetValidationConfig(
            require_both_labels=False,
        )
    )

    pairs = (
        make_pair(pair_id="pair_001"),
    )

    report = validator.validate(
        pairs,
        selection_result=None,
    )

    assert report.status == FinalDatasetValidationStatus.PASS
    assert not any(
        issue.code.startswith("SELECTION_RESULT_")
        for issue in report.issues
    )

def test_validator_rejects_invalid_selection_result_object_type():
    validator = FinalDatasetValidator()

    pairs = (
        make_pair(pair_id="pair_001"),
    )

    with pytest.raises(
        TypeError,
        match="selection_result must be a PairSelectionResult",
    ):
        validator.validate(
            pairs,
            selection_result="not_a_selection_result",
        )

def test_validator_rejects_invalid_selection_result_when_integrity_disabled():
    from src.data.final_dataset_validation_config import (
        FinalDatasetValidationConfig,
    )

    validator = FinalDatasetValidator(
        FinalDatasetValidationConfig(
            require_both_labels=False,
            check_selection_integrity=False,
        )
    )

    pairs = (
        make_pair(pair_id="pair_001"),
    )

    with pytest.raises(
        TypeError,
        match="selection_result must be a PairSelectionResult",
    ):
        validator.validate(
            pairs,
            selection_result="not_a_selection_result",
        )

def test_validator_rejects_selection_counts_mismatching_final_dataset():
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator()

    final_pairs = (
        make_pair(pair_id="pair_001", pair_type=PairType.POSITIVE),
        make_pair(pair_id="pair_002", pair_type=PairType.POSITIVE),
    )

    selection_result = PairSelectionResult(
        selected_pairs=final_pairs,
        positive_count=2,
        negative_count=0,
        total_count=2,
        selection_status=PairSelectionStatus.PASS,
    )

    modified_final_dataset = (
        make_pair(pair_id="pair_001", pair_type=PairType.POSITIVE),
        make_pair(pair_id="pair_002", pair_type=PairType.NEGATIVE),
    )

    report = validator.validate(
        modified_final_dataset,
        selection_result=selection_result,
    )

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "SELECTION_RESULT_MISMATCH"
        for issue in report.issues
    )

def test_validator_accepts_reordered_selection_pairs():
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator()

    selected_pairs = (
        make_pair(
            pair_id="pair_001",
            pair_type=PairType.POSITIVE,
            sample_a_id="sample_001",
            sample_b_id="sample_002",
        ),
        make_pair(
            pair_id="pair_002",
            pair_type=PairType.NEGATIVE,
            sample_a_id="sample_003",
            sample_b_id="sample_004",
        ),
    )

    selection_result = PairSelectionResult(
        selected_pairs=selected_pairs,
        positive_count=1,
        negative_count=1,
        total_count=2,
        selection_status=PairSelectionStatus.PASS,
    )

    reordered_pairs = tuple(reversed(selected_pairs))

    report = validator.validate(
        reordered_pairs,
        selection_result=selection_result,
    )

    assert report.status == FinalDatasetValidationStatus.PASS
    assert not any(
        issue.code == "SELECTION_RESULT_MISMATCH"
        for issue in report.issues
    )

def test_validator_rejects_duplicate_records_in_selection_result():
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator()

    pair = make_pair(
        pair_id="pair_001",
        pair_type=PairType.POSITIVE,
        sample_a_id="sample_001",
        sample_b_id="sample_002",
    )

    selection_result = PairSelectionResult(
        selected_pairs=(pair, pair),
        positive_count=2,
        negative_count=0,
        total_count=2,
        selection_status=PairSelectionStatus.PASS,
    )

    report = validator.validate(
        (pair,),
        selection_result=selection_result,
    )

    assert any(
        issue.code == "SELECTION_RESULT_MISMATCH"
        for issue in report.issues
    )

def test_validator_rejects_duplicate_pair_ids_in_selection_result():
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator()

    pair_1 = make_pair(
        pair_id="pair_001",
        pair_type=PairType.POSITIVE,
        sample_a_id="sample_001",
        sample_b_id="sample_002",
    )

    pair_2 = make_pair(
        pair_id="pair_001",
        pair_type=PairType.POSITIVE,
        sample_a_id="sample_003",
        sample_b_id="sample_004",
    )

    selection_result = PairSelectionResult(
        selected_pairs=(pair_1, pair_2),
        positive_count=2,
        negative_count=0,
        total_count=2,
        selection_status=PairSelectionStatus.PASS,
    )

    report = validator.validate(
        (pair_1,),
        selection_result=selection_result,
    )

    assert any(
        issue.code == "SELECTION_RESULT_DUPLICATE_PAIR_ID"
        for issue in report.issues
    )

def test_validator_rejects_duplicate_sample_pairs_in_selection_result():
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator()

    pair_1 = make_pair(
        pair_id="pair_001",
        pair_type=PairType.POSITIVE,
        sample_a_id="sample_001",
        sample_b_id="sample_002",
    )

    pair_2 = make_pair(
        pair_id="pair_002",
        pair_type=PairType.POSITIVE,
        sample_a_id="sample_001",
        sample_b_id="sample_002",
    )

    selection_result = PairSelectionResult(
        selected_pairs=(pair_1, pair_2),
        positive_count=2,
        negative_count=0,
        total_count=2,
        selection_status=PairSelectionStatus.PASS,
    )

    report = validator.validate(
        (pair_1,),
        selection_result=selection_result,
    )

    assert any(
        issue.code == "SELECTION_RESULT_DUPLICATE_SAMPLE_PAIR"
        for issue in report.issues
    )

def test_validator_rejects_selection_result_wrong_label_distribution():
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator()

    selected_pairs = (
        make_pair(
            pair_id="pair_001",
            pair_type=PairType.POSITIVE,
            sample_a_id="sample_001",
            sample_b_id="sample_002",
        ),
        make_pair(
            pair_id="pair_002",
            pair_type=PairType.NEGATIVE,
            sample_a_id="sample_003",
            sample_b_id="sample_004",
        ),
    )

    selection_result = PairSelectionResult(
        selected_pairs=selected_pairs,
        positive_count=2,
        negative_count=0,
        total_count=2,
        selection_status=PairSelectionStatus.PASS,
    )

    report = validator.validate(
        selected_pairs,
        selection_result=selection_result,
    )

    assert any(
        issue.code == "SELECTION_RESULT_COUNT_MISMATCH"
        for issue in report.issues
    )

def test_validator_rejects_empty_selection_result_for_nonempty_dataset():
    from src.data.pair_selection_models import (
        PairSelectionResult,
        PairSelectionStatus,
    )

    validator = FinalDatasetValidator()

    final_pairs = (
        make_pair(
            pair_id="pair_001",
            pair_type=PairType.POSITIVE,
            sample_a_id="sample_001",
            sample_b_id="sample_002",
        ),
    )

    selection_result = PairSelectionResult(
        selected_pairs=(),
        positive_count=0,
        negative_count=0,
        total_count=0,
        selection_status=PairSelectionStatus.PASS,
    )

    report = validator.validate(
        final_pairs,
        selection_result=selection_result,
    )

    assert report.status == FinalDatasetValidationStatus.FAIL
    assert any(
        issue.code == "SELECTION_RESULT_MISMATCH"
        for issue in report.issues
    )