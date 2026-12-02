from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from src.data.pair_validation_models import (
    PairValidationExecutionError,
    PairValidationIssue,
    PairValidationReport,
    PairValidationResult,
    ValidationSeverity,
)
from src.data.pair_schema_reference_validator import (
    PairSchemaReferenceValidator,
)
from src.data.pair_semantic_validator import (
    PairSemanticValidator,
)
from src.data.pair_integrity_validator import (
    PairIntegrityValidator,
)
from src.data.dataset_language_contract_validator import (
    DatasetLanguageContractValidator,
)


@dataclass(frozen=True)
class PairCrossValidationConfig:
    validator_version: str = "1.0.0"


class PairCrossValidator:
    """
    Coordinates schema/reference, semantic, integrity, and dataset-language
    validation.

    Validation issues and execution errors are aggregated separately.
    Input pairs are not repaired, filtered, or mutated.
    """

    def __init__(
        self,
        config: PairCrossValidationConfig | None = None,
        schema_validator: PairSchemaReferenceValidator | None = None,
        semantic_validator: PairSemanticValidator | None = None,
        integrity_validator: PairIntegrityValidator | None = None,
        contract_validator: DatasetLanguageContractValidator | None = None,
    ) -> None:
        self.config = config or PairCrossValidationConfig()

        self.schema_validator = (
            schema_validator or PairSchemaReferenceValidator()
        )
        self.semantic_validator = (
            semantic_validator or PairSemanticValidator()
        )
        self.integrity_validator = (
            integrity_validator or PairIntegrityValidator()
        )
        self.contract_validator = (
            contract_validator or DatasetLanguageContractValidator()
        )

    @staticmethod
    def _get(record: Any, key: str, default=None):
        if isinstance(record, Mapping):
            return record.get(key, default)
        return getattr(record, key, default)

    @classmethod
    def _pair_id(cls, pair: Any) -> str | None:
        pair_id = cls._get(pair, "pair_id")
        if isinstance(pair_id, str) and pair_id.strip():
            return pair_id
        return None

    @classmethod
    def _execution_issue(
        cls,
        pair_id: str,
        error: PairValidationExecutionError,
    ) -> PairValidationIssue:
        details = (
            ("validator_name", error.validator_name),
            ("exception_type", error.exception_type),
            ("exception_message", error.message),
        )

        return PairValidationIssue(
            rule_id="VALIDATOR_EXECUTION_ERROR",
            severity=ValidationSeverity.ERROR,
            message=(
                f"Validator '{error.validator_name}' failed to execute: "
                f"{error.exception_type}: {error.message}"
            ),
            pair_id=pair_id,
            details=details,
        )

    @staticmethod
    def _aggregate_reports(
        reports: Sequence[PairValidationReport],
        validator_version: str,
        execution_errors: Sequence[PairValidationExecutionError] = (),
    ) -> PairValidationReport:
        issues_by_pair_id: dict[
            str, list[PairValidationIssue]
        ] = defaultdict(list)

        for report in reports:
            for result in report.pair_results:
                issues_by_pair_id[result.pair_id].extend(result.issues)

        results = [
            PairValidationResult(
                pair_id=pair_id,
                issues=tuple(issues),
            )
            for pair_id, issues in sorted(
                issues_by_pair_id.items()
            )
        ]

        return PairValidationReport.from_results(
            results,
            validator_version=validator_version,
            execution_errors=execution_errors,
        )

    def validate_pair(
        self,
        pair: Any,
        samples: Mapping[str, Any],
        variants: Mapping[str, Any],
        screening_records: Mapping | None = None,
        duplicate_groups: Mapping | None = None,
    ) -> PairValidationResult:
        report = self.validate_batch(
            pairs=[pair],
            samples=samples,
            variants=variants,
            screening_records=screening_records,
            duplicate_groups=duplicate_groups,
        )

        pair_id = self._pair_id(pair)

        if pair_id is None:
            pair_id = "__invalid_pair_id__"

        for result in report.pair_results:
            if result.pair_id == pair_id:
                execution_issues = tuple(
                    self._execution_issue(pair_id, error)
                    for error in report.execution_errors
                )

                return PairValidationResult(
                    pair_id=pair_id,
                    issues=result.issues + execution_issues,
                )

        # An empty or incomplete report is never silently treated as PASS.
        issues = tuple(
            self._execution_issue(pair_id, error)
            for error in report.execution_errors
        )

        if not issues:
            issues = (
                PairValidationIssue(
                    rule_id="VALIDATION_RESULT_MISSING",
                    severity=ValidationSeverity.ERROR,
                    message=(
                        "Cross-validator completed without producing "
                        "a result for the requested pair"
                    ),
                    pair_id=pair_id,
                ),
            )

        return PairValidationResult(
            pair_id=pair_id,
            issues=issues,
        )

    def validate_batch(
        self,
        pairs: Sequence[Any],
        samples: Mapping[str, Any],
        variants: Mapping[str, Any],
        screening_records: Mapping | None = None,
        duplicate_groups: Mapping | None = None,
    ) -> PairValidationReport:
        screening_records = (
            {} if screening_records is None else screening_records
        )
        duplicate_groups = (
            {} if duplicate_groups is None else duplicate_groups
        )

        validator_calls = (
            (
                "PairSchemaReferenceValidator",
                self.schema_validator.validate_batch,
                {
                    "pairs": pairs,
                    "samples": samples,
                },
            ),
            (
                "PairSemanticValidator",
                self.semantic_validator.validate_batch,
                {
                    "pairs": pairs,
                    "samples": samples,
                    "variants": variants,
                    "screening_records": screening_records,
                    "duplicate_groups": duplicate_groups,
                },
            ),
            (
                "PairIntegrityValidator",
                self.integrity_validator.validate_batch,
                {
                    "pairs": pairs,
                    "samples": samples,
                    "duplicate_groups": duplicate_groups,
                },
            ),
            (
                "DatasetLanguageContractValidator",
                self.contract_validator.validate_batch,
                {
                    "pairs": pairs,
                    "samples": samples,
                },
            ),
        )

        reports: list[PairValidationReport] = []
        execution_errors: list[PairValidationExecutionError] = []

        for validator_name, validate_method, kwargs in validator_calls:
            try:
                report = validate_method(**kwargs)

                if not isinstance(report, PairValidationReport):
                    raise TypeError(
                        f"{validator_name} returned "
                        f"{type(report).__name__}, expected PairValidationReport"
                    )

                reports.append(report)

            except Exception as exc:
                execution_errors.append(
                    PairValidationExecutionError(
                        validator_name=validator_name,
                        exception_type=type(exc).__name__,
                        message=str(exc) or repr(exc),
                    )
                )

        # Preserve successful validator reports even when another validator fails.
        # Execution errors force aggregate status to FAIL.
        aggregate = self._aggregate_reports(
            reports=reports,
            validator_version=self.config.validator_version,
            execution_errors=execution_errors,
        )

        return aggregate
