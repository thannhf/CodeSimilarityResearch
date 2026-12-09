from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from src.data.canonical_metadata import (
    CanonicalMetadataError,
    CanonicalSampleMetadata,
    normalize_split,
    validate_metadata_collection,
)


@dataclass(frozen=True)
class ProblemSplitValidationIssue:
    code: str
    message: str


class ProblemSplitLeakageValidator:
    """Validate problem isolation from canonical original metadata."""

    @staticmethod
    def _record(value: Any) -> CanonicalSampleMetadata:
        if isinstance(value, CanonicalSampleMetadata):
            value = value.to_row()
        if not isinstance(value, Mapping):
            raise CanonicalMetadataError(
                "Canonical metadata rows must be mappings or "
                "CanonicalSampleMetadata records."
            )
        return CanonicalSampleMetadata.from_mapping(value)

    @classmethod
    def build_problem_split_mapping(
        cls,
        original_metadata: Iterable[Any],
    ) -> dict[str, str]:
        records = [cls._record(row) for row in original_metadata]
        if any(record.original_sample_id is not None for record in records):
            raise CanonicalMetadataError(
                "Problem split mapping accepts only original metadata."
            )
        validate_metadata_collection(records)

        problem_splits: dict[str, str] = {}
        for record in records:
            previous_split = problem_splits.setdefault(
                record.problem_id,
                record.split,
            )
            if previous_split != record.split:
                raise CanonicalMetadataError(
                    f"Problem {record.problem_id!r} appears in multiple "
                    f"splits: {previous_split!r} and {record.split!r}."
                )
        return problem_splits

    @classmethod
    def validate(
        cls,
        pairs: Iterable[Any],
        canonical_metadata: Iterable[Any] | None,
    ) -> tuple[ProblemSplitValidationIssue, ...]:
        pair_list = tuple(pairs)
        if canonical_metadata is None:
            if not pair_list:
                return ()
            return (
                ProblemSplitValidationIssue(
                    code="PROBLEM_SPLIT_METADATA_MISSING",
                    message=(
                        "Canonical original metadata is required to verify "
                        "problem-level split isolation."
                    ),
                ),
            )

        try:
            records = [cls._record(row) for row in canonical_metadata]
            validate_metadata_collection(records)
        except CanonicalMetadataError as exc:
            return (
                ProblemSplitValidationIssue(
                    code="CANONICAL_METADATA_INVALID",
                    message=str(exc),
                ),
            )

        originals = [
            record
            for record in records
            if record.original_sample_id is None
        ]
        if pair_list and not originals:
            return (
                ProblemSplitValidationIssue(
                    code="PROBLEM_SPLIT_ORIGINALS_MISSING",
                    message=(
                        "Canonical original metadata is required to build "
                        "the problem split mapping."
                    ),
                ),
            )

        try:
            problem_splits = cls.build_problem_split_mapping(originals)
        except CanonicalMetadataError as exc:
            return (
                ProblemSplitValidationIssue(
                    code="PROBLEM_SPLIT_LEAKAGE",
                    message=str(exc),
                ),
            )

        metadata_by_id = {
            record.sample_id: record
            for record in records
        }
        issues: list[ProblemSplitValidationIssue] = []
        pair_splits_by_problem: dict[str, set[str]] = {}

        for pair in pair_list:
            pair_id = cls._get(pair, "pair_id", "")
            pair_split_value = cls._get(pair, "split")
            if hasattr(pair_split_value, "value"):
                pair_split_value = pair_split_value.value
            try:
                pair_split = normalize_split(pair_split_value)
            except CanonicalMetadataError as exc:
                issues.append(
                    ProblemSplitValidationIssue(
                        code="PAIR_SPLIT_INVALID",
                        message=f"Pair {pair_id!r} has invalid split: {exc}",
                    )
                )
                continue

            for endpoint in ("a", "b"):
                sample_id = cls._get(pair, f"sample_{endpoint}_id")
                sample = metadata_by_id.get(sample_id)
                if sample is None:
                    issues.append(
                        ProblemSplitValidationIssue(
                            code="PAIR_SAMPLE_METADATA_MISSING",
                            message=(
                                f"Pair {pair_id!r} references sample "
                                f"{sample_id!r} without canonical metadata."
                            ),
                        )
                    )
                    continue

                pair_problem_id = cls._get(pair, f"problem_{endpoint}_id")
                if pair_problem_id != sample.problem_id:
                    issues.append(
                        ProblemSplitValidationIssue(
                            code="PAIR_PROBLEM_METADATA_MISMATCH",
                            message=(
                                f"Pair {pair_id!r} problem_{endpoint}_id "
                                "does not match canonical sample metadata."
                            ),
                        )
                    )

                pair_splits_by_problem.setdefault(
                    sample.problem_id,
                    set(),
                ).add(pair_split)

                expected_split = problem_splits.get(sample.problem_id)
                if expected_split is None:
                    issues.append(
                        ProblemSplitValidationIssue(
                            code="PROBLEM_SPLIT_MAPPING_MISSING",
                            message=(
                                f"No original split is recorded for problem "
                                f"{sample.problem_id!r}."
                            ),
                        )
                    )
                    continue
                if sample.split != expected_split:
                    issues.append(
                        ProblemSplitValidationIssue(
                            code="VARIANT_PROBLEM_SPLIT_MISMATCH",
                            message=(
                                f"Sample {sample.sample_id!r} split "
                                f"{sample.split!r} does not match problem "
                                f"{sample.problem_id!r} split "
                                f"{expected_split!r}."
                            ),
                        )
                    )
                if pair_split != expected_split:
                    issues.append(
                        ProblemSplitValidationIssue(
                            code="PAIR_PROBLEM_SPLIT_MISMATCH",
                            message=(
                                f"Pair {pair_id!r} split {pair_split!r} "
                                f"does not match problem "
                                f"{sample.problem_id!r} split "
                                f"{expected_split!r}."
                            ),
                        )
                    )

        for problem_id, observed_splits in pair_splits_by_problem.items():
            if len(observed_splits) > 1:
                issues.append(
                    ProblemSplitValidationIssue(
                        code="PROBLEM_SPLIT_LEAKAGE",
                        message=(
                            f"Problem {problem_id!r} appears in final pairs "
                            f"across splits {sorted(observed_splits)!r}."
                        ),
                    )
                )

        return tuple(issues)

    @staticmethod
    def _get(record: Any, key: str, default: Any = None) -> Any:
        if isinstance(record, Mapping):
            return record.get(key, default)
        return getattr(record, key, default)
