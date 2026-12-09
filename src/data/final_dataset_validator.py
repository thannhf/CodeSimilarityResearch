from __future__ import annotations

import hashlib
import json
from collections import Counter
from collections.abc import Iterable, Mapping
from dataclasses import asdict
from typing import Any

from src.data.final_dataset_validation_config import (
    FinalDatasetValidationConfig,
)
from src.data.final_dataset_validation_models import (
    FinalDatasetValidationIssue,
    FinalDatasetValidationReport,
    FinalDatasetValidationStatus,
)
from src.data.pair_models import PairRecord, PairSplit
from src.data.pair_selection_models import PairSelectionResult
from src.data.canonical_metadata import (
    CanonicalMetadataError,
    CanonicalSampleMetadata,
    normalize_language,
)
from src.data.dataset_language_contract_validator import (
    DatasetLanguageContractValidator,
)
from src.data.pair_schema_reference_validator import (
    PairSchemaReferenceValidator,
)
from src.data.problem_split_leakage_validator import (
    ProblemSplitLeakageValidator,
)

class FinalDatasetValidator:
    def __init__(
        self,
        config: FinalDatasetValidationConfig | None = None,
    ) -> None:
        self.config = config or FinalDatasetValidationConfig()

    @staticmethod
    def _resolve_status(
        issues: list[FinalDatasetValidationIssue],
    ) -> FinalDatasetValidationStatus:
        if any(
            issue.severity == FinalDatasetValidationStatus.FAIL
            for issue in issues
        ):
            return FinalDatasetValidationStatus.FAIL

        if any(
            issue.severity == FinalDatasetValidationStatus.WARNING
            for issue in issues
        ):
            return FinalDatasetValidationStatus.WARNING

        return FinalDatasetValidationStatus.PASS

    def validate(
        self,
        pairs: Iterable[PairRecord],
        selection_result: PairSelectionResult | None = None,
        *,
        canonical_metadata: (
            Iterable[CanonicalSampleMetadata | Mapping[str, Any]] | None
        ) = None,
        config_fingerprint: str | None = None,
    ) -> FinalDatasetValidationReport:
        pair_list = tuple(pairs)
        if config_fingerprint is not None and (
            not isinstance(config_fingerprint, str)
            or len(config_fingerprint) != 64
            or any(
                character not in "0123456789abcdef"
                for character in config_fingerprint
            )
        ):
            raise ValueError(
                "config_fingerprint must be a lowercase SHA-256 digest."
            )

        for pair in pair_list:
            if not isinstance(pair, PairRecord):
                raise TypeError(
                    "All items must be PairRecord instances."
                )

        if selection_result is not None and not isinstance(
            selection_result,
            PairSelectionResult,
        ):
            raise TypeError(
                "selection_result must be a PairSelectionResult."
            )

        if self.config.require_non_empty and not pair_list:
            raise ValueError(
                "Final dataset must not be empty."
            )

        canonical_rows = (
            tuple(canonical_metadata)
            if canonical_metadata is not None
            else None
        )

        positive_count = sum(
            pair.label == 1 for pair in pair_list
        )
        negative_count = sum(
            pair.label == 0 for pair in pair_list
        )

        issues: list[FinalDatasetValidationIssue] = []

        if (
            pair_list
            and canonical_rows is None
            and not self.config.check_problem_split_integrity
        ):
            issues.append(
                FinalDatasetValidationIssue(
                    code="CANONICAL_METADATA_MISSING",
                    message=(
                        "Canonical endpoint metadata is required for final "
                        "pair validation."
                    ),
                    severity=FinalDatasetValidationStatus.FAIL,
                )
            )

        if self.config.check_problem_split_integrity:
            for problem_issue in ProblemSplitLeakageValidator.validate(
                pair_list,
                canonical_rows,
            ):
                issues.append(
                    FinalDatasetValidationIssue(
                        code=problem_issue.code,
                        message=problem_issue.message,
                        severity=FinalDatasetValidationStatus.FAIL,
                    )
                )

        if canonical_rows is not None:
            samples = self._canonical_sample_index(canonical_rows)
            schema_validator = PairSchemaReferenceValidator()
            language_validator = (
                DatasetLanguageContractValidator()
                if self.config.check_language_integrity
                else None
            )
            for pair in pair_list:
                pair_reports = [schema_validator.validate_pair(pair, samples)]
                if language_validator is not None:
                    pair_reports.append(
                        language_validator.validate_pair(pair, samples)
                    )
                for result in pair_reports:
                    for pair_issue in result.issues:
                        issues.append(
                            FinalDatasetValidationIssue(
                                code=pair_issue.rule_id,
                                message=pair_issue.message,
                                severity=FinalDatasetValidationStatus.FAIL,
                                pair_id=pair_issue.pair_id or result.pair_id,
                                field=pair_issue.field,
                                details=pair_issue.details,
                            )
                        )

            issues.extend(
                self._validate_pair_lineage(pair_list, samples)
            )

        if self.config.check_language_integrity:
            for pair in pair_list:
                if pair.language is None:
                    issues.append(
                        FinalDatasetValidationIssue(
                            code="PAIR_LANGUAGE_MISSING",
                            message=(
                                f"Pair {pair.pair_id} is missing language "
                                "metadata."
                            ),
                            severity=FinalDatasetValidationStatus.FAIL,
                            pair_id=pair.pair_id,
                            field="language",
                        )
                    )
                    continue
                try:
                    normalized_language = normalize_language(pair.language)
                except CanonicalMetadataError as exc:
                    issues.append(
                        FinalDatasetValidationIssue(
                            code="PAIR_LANGUAGE_INVALID",
                            message=(
                                f"Pair {pair.pair_id} has invalid language: "
                                f"{exc}"
                            ),
                            severity=FinalDatasetValidationStatus.FAIL,
                            pair_id=pair.pair_id,
                            field="language",
                        )
                    )
                    continue
                if normalized_language != pair.language:
                    issues.append(
                        FinalDatasetValidationIssue(
                            code="PAIR_LANGUAGE_NOT_CANONICAL",
                            message=(
                                f"Pair {pair.pair_id} language is not "
                                "canonical."
                            ),
                            severity=FinalDatasetValidationStatus.FAIL,
                            pair_id=pair.pair_id,
                            field="language",
                        )
                    )

        if self.config.check_duplicate_pair_ids:
            pair_id_counts = Counter(
                pair.pair_id for pair in pair_list
            )

            duplicate_ids = [
                pair_id
                for pair_id, count in pair_id_counts.items()
                if count > 1
            ]

            if duplicate_ids:
                issues.append(
                    FinalDatasetValidationIssue(
                        code="DUPLICATE_PAIR_ID",
                        message=(
                            "Duplicate pair IDs found: "
                            f"{duplicate_ids}"
                        ),
                        severity=FinalDatasetValidationStatus.FAIL,
                    )
                )

        if self.config.check_duplicate_sample_pairs:
            sample_pair_counts = Counter(
                (pair.sample_a_id, pair.sample_b_id)
                for pair in pair_list
            )

            duplicate_sample_pairs = [
                sample_pair
                for sample_pair, count in sample_pair_counts.items()
                if count > 1
            ]

            if duplicate_sample_pairs:
                issues.append(
                    FinalDatasetValidationIssue(
                        code="DUPLICATE_SAMPLE_PAIR",
                        message=(
                            "Duplicate sample pairs found: "
                            f"{duplicate_sample_pairs}"
                        ),
                        severity=FinalDatasetValidationStatus.FAIL,
                    )
                )

        if self.config.require_both_labels:
            if positive_count == 0:
                issues.append(
                    FinalDatasetValidationIssue(
                        code="MISSING_POSITIVE_LABEL",
                        message="Dataset contains no positive pairs.",
                        severity=FinalDatasetValidationStatus.FAIL,
                    )
                )

            if negative_count == 0:
                issues.append(
                    FinalDatasetValidationIssue(
                        code="MISSING_NEGATIVE_LABEL",
                        message="Dataset contains no negative pairs.",
                        severity=FinalDatasetValidationStatus.FAIL,
                    )
                )

        if self.config.check_split_integrity:
            sample_splits: dict[str, set[PairSplit]] = {}
            lineage_splits: dict[str, set[PairSplit]] = {}

            for pair in pair_list:
                sample_splits.setdefault(
                    pair.sample_a_id, set()
                ).add(pair.split)

                sample_splits.setdefault(
                    pair.sample_b_id, set()
                ).add(pair.split)
                lineage_splits.setdefault(pair.source_a_id, set()).add(pair.split)
                lineage_splits.setdefault(pair.source_b_id, set()).add(pair.split)

            leaked_samples = {
                sample_id: splits
                for sample_id, splits in sample_splits.items()
                if len(splits) > 1
            }

            if leaked_samples:
                issues.append(
                    FinalDatasetValidationIssue(
                        code="SPLIT_SAMPLE_LEAKAGE",
                        message=(
                            "Samples appear across multiple splits: "
                            f"{leaked_samples}"
                        ),
                        severity=FinalDatasetValidationStatus.FAIL,
                    )
                )
            leaked_lineages = sorted(
                lineage for lineage, splits in lineage_splits.items() if len(splits) > 1
            )
            if leaked_lineages:
                issues.append(FinalDatasetValidationIssue(
                    code="SPLIT_LINEAGE_LEAKAGE",
                    message=f"Source lineages appear across multiple splits: {leaked_lineages}",
                    severity=FinalDatasetValidationStatus.FAIL,
                ))

        if (self.config.check_selection_integrity and selection_result is not None):
            for pair in selection_result.selected_pairs:
                if not isinstance(pair, PairRecord):
                    raise TypeError(
                        "All selection_result items must be PairRecord instances."
                    )
                
            selection_pair_ids = [
                pair.pair_id
                for pair in selection_result.selected_pairs
            ]

            duplicate_selection_pair_ids = sorted(
                pair_id
                for pair_id, count in Counter(
                    selection_pair_ids
                ).items()
                if count > 1
            )

            if duplicate_selection_pair_ids:
                issues.append(
                    FinalDatasetValidationIssue(
                        code="SELECTION_RESULT_DUPLICATE_PAIR_ID",
                        message=(
                            "Duplicate pair IDs found in selection_result: "
                            f"{duplicate_selection_pair_ids}"
                        ),
                        severity=FinalDatasetValidationStatus.FAIL,
                    )
                )

            selection_sample_pairs = [
                tuple(sorted((pair.sample_a_id, pair.sample_b_id)))
                for pair in selection_result.selected_pairs
            ]

            duplicate_selection_sample_pairs = sorted(
                sample_pair
                for sample_pair, count in Counter(
                    selection_sample_pairs
                ).items()
                if count > 1
            )

            if duplicate_selection_sample_pairs:
                issues.append(
                    FinalDatasetValidationIssue(
                        code="SELECTION_RESULT_DUPLICATE_SAMPLE_PAIR",
                        message=(
                            "Duplicate sample pairs found in selection_result: "
                            f"{duplicate_selection_sample_pairs}"
                        ),
                        severity=FinalDatasetValidationStatus.FAIL,
                    )
                )

            if Counter(pair_list) != Counter(selection_result.selected_pairs):
                issues.append(
                    FinalDatasetValidationIssue(
                        code="SELECTION_RESULT_MISMATCH",
                        message=(
                            "Final dataset does not match "
                            "selection_result selected_pairs."
                        ),
                        severity=FinalDatasetValidationStatus.FAIL,
                    )
                )

            actual_positive_count = sum(
                pair.label == 1
                for pair in selection_result.selected_pairs
            )

            actual_negative_count = sum(
                pair.label == 0
                for pair in selection_result.selected_pairs
            )

            actual_total_count = len(
                selection_result.selected_pairs
            )

            if (
                actual_positive_count != selection_result.positive_count
                or actual_negative_count != selection_result.negative_count
                or actual_total_count != selection_result.total_count
            ):
                issues.append(
                    FinalDatasetValidationIssue(
                        code="SELECTION_RESULT_COUNT_MISMATCH",
                        message=(
                            "Selection result counts do not match "
                            "its selected pairs."
                        ),
                        severity=FinalDatasetValidationStatus.FAIL,
                    )
                )

            if (
                selection_result.selection_status.value == "WARNING"
            ):
                issues.append(
                    FinalDatasetValidationIssue(
                        code="SELECTION_RESULT_WARNING",
                        message=(
                            "Pair selection completed with warnings."
                        ),
                        severity=FinalDatasetValidationStatus.WARNING,
                    )
                )

            if selection_result.selection_status.value == "FAIL":
                issues.append(
                    FinalDatasetValidationIssue(
                        code="SELECTION_RESULT_FAILURE",
                        message=(
                            "Pair selection completed with failure."
                        ),
                        severity=FinalDatasetValidationStatus.FAIL,
                    )
                )

        status = self._resolve_status(issues)
        try:
            fingerprint = dataset_payload_fingerprint(pair_list)
        except (AttributeError, TypeError, ValueError):
            fingerprint = ""

        return FinalDatasetValidationReport(
            status=status,
            total_pairs=len(pair_list),
            positive_count=positive_count,
            negative_count=negative_count,
            issues=tuple(issues),
        )
