from dataclasses import dataclass
from src.data.pair_cross_validator import PairCrossValidator
from src.data.pair_validation_models import (
    PairValidationIssue,
    PairValidationResult,
    PairValidationReport,
    ValidationSeverity,
)
from types import SimpleNamespace
from src.data.positive_pair_generator import PositivePairGenerator
from src.data.pair_validation_models import PairValidationStatus

@dataclass
class Pair:
    pair_id: str
    sample_a_id: str
    sample_b_id: str

class StubValidator:
    def __init__(self, report):
        self.report = report

    def validate_batch(self, **kwargs):
        return self.report


def make_issue(rule_id, pair_id):
    return PairValidationIssue(
        rule_id=rule_id,
        severity=ValidationSeverity.ERROR,
        message=f"Test issue: {rule_id}",
        pair_id=pair_id,
    )


def make_report(results, version="test"):
    return PairValidationReport.from_results(
        results,
        validator_version=version,
    )


def test_cross_validator_preserves_all_issues():
    pair_id = "pair_001"

    schema_report = make_report([
        PairValidationResult(
            pair_id=pair_id,
            issues=(make_issue("SCHEMA_ERROR", pair_id),),
        )
    ])

    semantic_report = make_report([
        PairValidationResult(
            pair_id=pair_id,
            issues=(make_issue("SEMANTIC_ERROR", pair_id),),
        )
    ])

    integrity_report = make_report([
        PairValidationResult(
            pair_id=pair_id,
            issues=(make_issue("INTEGRITY_ERROR", pair_id),),
        )
    ])

    contract_report = make_report([])

    validator = PairCrossValidator(
        schema_validator=StubValidator(schema_report),
        semantic_validator=StubValidator(semantic_report),
        integrity_validator=StubValidator(integrity_report),
        contract_validator=StubValidator(contract_report),
    )

    report = validator.validate_batch(
        pairs=[{"pair_id": pair_id}],
        samples={},
        variants={},
    )

    assert len(report.pair_results) == 1

    result = report.pair_results[0]

    assert result.pair_id == pair_id
    assert len(result.issues) == 3

    rule_ids = {issue.rule_id for issue in result.issues}

    assert rule_ids == {
        "SCHEMA_ERROR",
        "SEMANTIC_ERROR",
        "INTEGRITY_ERROR",
    }

def test_cross_validator_aggregates_multiple_pair_ids():
    report_a = make_report([
        PairValidationResult(
            pair_id="pair_a",
            issues=(make_issue("ERROR_A", "pair_a"),),
        )
    ])

    report_b = make_report([
        PairValidationResult(
            pair_id="pair_b",
            issues=(make_issue("ERROR_B", "pair_b"),),
        )
    ])

    report_c = make_report([])

    validator = PairCrossValidator(
        schema_validator=StubValidator(report_a),
        semantic_validator=StubValidator(report_b),
        integrity_validator=StubValidator(report_c),
    )

    report = validator.validate_batch(
        pairs=[],
        samples={},
        variants={},
    )

    pair_ids = [result.pair_id for result in report.pair_results]

    assert pair_ids == ["pair_a", "pair_b"]


def test_cross_validator_empty_batch():
    empty_report = make_report([])

    validator = PairCrossValidator(
        schema_validator=StubValidator(empty_report),
        semantic_validator=StubValidator(empty_report),
        integrity_validator=StubValidator(empty_report),
    )

    report = validator.validate_batch(
        pairs=[],
        samples={},
        variants={},
    )

    assert report.pair_results == ()


def test_cross_validator_is_deterministic():
    report_a = make_report([
        PairValidationResult(
            pair_id="pair_b",
            issues=(make_issue("ERROR_B", "pair_b"),),
        ),
        PairValidationResult(
            pair_id="pair_a",
            issues=(make_issue("ERROR_A", "pair_a"),),
        ),
    ])

    empty_report = make_report([])

    validator = PairCrossValidator(
        schema_validator=StubValidator(report_a),
        semantic_validator=StubValidator(empty_report),
        integrity_validator=StubValidator(empty_report),
    )

    first = validator.validate_batch(
        pairs=[],
        samples={},
        variants={},
    )

    second = validator.validate_batch(
        pairs=[],
        samples={},
        variants={},
    )

    assert first.to_dict() == second.to_dict()
    assert [r.pair_id for r in first.pair_results] == [
        "pair_a",
        "pair_b",
    ]

def make_real_integration_fixtures():
    samples = {
        "orig_001": {
            "sample_id": "orig_001",
            "source_id": "lineage_001",
            "problem_id": "1",
            "split": "train",
            "language": "CPP",
        },
        "variant_001": {
            "sample_id": "variant_001",
            "source_id": "lineage_001",
            "original_sample_id": "orig_001",
            "problem_id": "1",
            "split": "train",
            "language": "CPP",
        },
        "orig_002": {
            "sample_id": "orig_002",
            "source_id": "lineage_002",
            "problem_id": "2",
            "split": "train",
            "language": "CPP",
        },
    }

    variants = {
        "variant_001": {
            "variant_id": "variant_001",
            "original_sample_id": "orig_001",
            "transformation_type": "whitespace",
            "validation_status": "PASS",
        }
    }

    pair = SimpleNamespace(
        pair_id=PositivePairGenerator.create_pair_id(
            "orig_001",
            "variant_001",
        ),
        sample_a_id="orig_001",
        sample_b_id="variant_001",
        label=1,
        pair_type="positive",
        split="train",
        language="CPP",
        source_a_id="lineage_001",
        source_b_id="lineage_001",
        problem_a_id="1",
        problem_b_id="1",
        generation_method="transformation:whitespace",
        created_seed=42,
    )

    return pair, samples, variants


def test_real_validators_integration_valid_positive_pair():
    pair, samples, variants = make_real_integration_fixtures()

    validator = PairCrossValidator()

    report = validator.validate_batch(
        pairs=[pair],
        samples=samples,
        variants=variants,
        screening_records={},
        duplicate_groups={},
    )

    assert len(report.pair_results) == 1

    result = report.pair_results[0]

    assert result.pair_id == pair.pair_id
    assert result.status == PairValidationStatus.PASS
    assert result.issues == ()


def test_real_validators_integration_preserves_schema_and_integrity_issues():
    pair, samples, variants = make_real_integration_fixtures()

    # Deliberately corrupt the pair ID and schema.
    pair.pair_id = "pair_invalid"
    pair.generation_method = ""

    validator = PairCrossValidator()

    report = validator.validate_batch(
        pairs=[pair],
        samples=samples,
        variants=variants,
        screening_records={},
        duplicate_groups={},
    )

    result = report.pair_results[0]
    rule_ids = {issue.rule_id for issue in result.issues}

    assert result.status.value == "FAIL"
    assert any("SCHEMA" in rule_id for rule_id in rule_ids)
    assert any("PAIR_ID" in rule_id for rule_id in rule_ids)

def test_cross_validator_aggregates_language_contract_issues():
    from src.data.pair_cross_validator import PairCrossValidator

    pair = Pair(
        pair_id="pair_1",
        sample_a_id="s1",
        sample_b_id="s2",
    )

    samples = {
        "s1": {"language": "C"},
        "s2": {"language": "CPP"},
    }

    validator = PairCrossValidator()

    report = validator.validate_batch(
        pairs=[pair],
        samples=samples,
        variants={},
    )

    result = next(
        item for item in report.pair_results
        if item.pair_id == "pair_1"
    )

    assert "CONTRACT_CROSS_LANGUAGE_PAIR" in {
        issue.rule_id for issue in result.issues
    }

class RaisingValidator:
    def __init__(self, exception):
        self.exception = exception
        self.calls = 0

    def validate_batch(self, **kwargs):
        self.calls += 1
        raise self.exception


def test_cross_validator_records_execution_error():
    broken = RaisingValidator(RuntimeError("semantic crash"))
    empty = StubValidator(make_report([]))

    validator = PairCrossValidator(
        schema_validator=empty,
        semantic_validator=broken,
        integrity_validator=empty,
        contract_validator=empty,
    )

    report = validator.validate_batch(
        pairs=[{"pair_id": "pair_001"}],
        samples={},
        variants={},
    )

    assert report.status == PairValidationStatus.FAIL
    assert report.execution_error_count == 1

    error = report.execution_errors[0]

    assert error.validator_name == "PairSemanticValidator"
    assert error.exception_type == "RuntimeError"
    assert error.message == "semantic crash"


def test_cross_validator_continues_after_validator_exception():
    broken = RaisingValidator(RuntimeError("crash"))
    later_validator = StubValidator(make_report([]))

    validator = PairCrossValidator(
        schema_validator=broken,
        semantic_validator=later_validator,
        integrity_validator=later_validator,
        contract_validator=later_validator,
    )

    report = validator.validate_batch(
        pairs=[],
        samples={},
        variants={},
    )

    assert broken.calls == 1
    assert report.execution_error_count == 1
    assert report.status == PairValidationStatus.FAIL


def test_validate_pair_never_returns_pass_on_execution_error():
    pair_id = "pair_001"

    passing_report = make_report([
        PairValidationResult(pair_id=pair_id),
    ])

    broken = RaisingValidator(RuntimeError("validator crash"))

    validator = PairCrossValidator(
        schema_validator=StubValidator(passing_report),
        semantic_validator=broken,
        integrity_validator=StubValidator(make_report([])),
        contract_validator=StubValidator(make_report([])),
    )

    result = validator.validate_pair(
        pair={"pair_id": pair_id},
        samples={},
        variants={},
    )

    assert result.status == PairValidationStatus.FAIL
    assert any(
        issue.rule_id == "VALIDATOR_EXECUTION_ERROR"
        for issue in result.issues
    )


def test_validate_pair_fails_when_result_missing():
    validator = PairCrossValidator(
        schema_validator=StubValidator(make_report([])),
        semantic_validator=StubValidator(make_report([])),
        integrity_validator=StubValidator(make_report([])),
        contract_validator=StubValidator(make_report([])),
    )

    result = validator.validate_pair(
        pair={"pair_id": "pair_missing"},
        samples={},
        variants={},
    )

    assert result.status == PairValidationStatus.FAIL
    assert any(
        issue.rule_id == "VALIDATION_RESULT_MISSING"
        for issue in result.issues
    )


def test_cross_validator_execution_errors_appear_in_to_dict():
    broken = RaisingValidator(ValueError("broken schema"))
    empty = StubValidator(make_report([]))

    validator = PairCrossValidator(
        schema_validator=broken,
        semantic_validator=empty,
        integrity_validator=empty,
        contract_validator=empty,
    )

    report = validator.validate_batch(
        pairs=[],
        samples={},
        variants={},
    )

    output = report.to_dict()

    assert output["status"] == "FAIL"
    assert output["execution_error_count"] == 1
    assert output["execution_errors"][0]["validator_name"] == (
        "PairSchemaReferenceValidator"
    )