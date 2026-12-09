from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from src.data.canonical_metadata import (
    CanonicalMetadataError,
    normalize_language as normalize_canonical_language,
)
from src.data.pair_validation_models import (
    PairValidationIssue,
    PairValidationReport,
    PairValidationResult,
    ValidationSeverity,
)

@dataclass(frozen=True)
class DatasetLanguageContractConfig:
    dataset_name: str | None = None
    expected_language: str | None = None
    validator_version: str = "1.0.0"

class DatasetLanguageContractValidator:
    """Fail-closed validation for pair endpoint dataset/language metadata."""

    def __init__(self, config: DatasetLanguageContractConfig | None = None):
        self.config = config or DatasetLanguageContractConfig()

    @staticmethod
    def _get(obj: Any, key: str, default: Any = None) -> Any:
        if isinstance(obj, Mapping):
            return obj.get(key, default)
        return getattr(obj, key, default)

    @staticmethod
    def normalize_language(value: Any) -> str | None:
        try:
            return normalize_canonical_language(value)
        except CanonicalMetadataError:
            return None

    @staticmethod
    def _dataset_names(metadata: Any) -> set[str]:
        raw = (
            DatasetLanguageContractValidator._get(metadata, "dataset_name")
            or DatasetLanguageContractValidator._get(metadata, "dataset_id")
            or DatasetLanguageContractValidator._get(metadata, "dataset")
        )
        if isinstance(raw, str) and raw.strip():
            return {raw.strip()}
        if isinstance(raw, Sequence) and not isinstance(raw, (str, bytes)):
            return {item.strip() for item in raw if isinstance(item, str) and item.strip()}
        return set()

    @staticmethod
    def _issue(rule_id: str, message: str, pair_id: str | None, field: str):
        return PairValidationIssue(
            rule_id=rule_id,
            severity=ValidationSeverity.ERROR,
            message=message,
            pair_id=pair_id,
            field=field,
            details=(),
        )

    def validate_pair(self, pair: Any, samples: Mapping[str, Any]) -> PairValidationResult:
        pair_id = self._get(pair, "pair_id")
        issues: list[PairValidationIssue] = []
        a_id = self._get(pair, "sample_a_id")
        b_id = self._get(pair, "sample_b_id")
        pair_language_value = self._get(pair, "language")
        pair_language = self.normalize_language(pair_language_value)
        if pair_language is None:
            issues.append(self._issue(
                "CONTRACT_PAIR_LANGUAGE_MISSING_OR_UNSUPPORTED",
                f"Pair language is missing or unsupported: {pair_language_value!r}",
                pair_id, "language",
            ))
        a = samples.get(a_id) if isinstance(a_id, str) else None
        b = samples.get(b_id) if isinstance(b_id, str) else None

        # This validator is additive; the reference validator reports missing samples.
        for endpoint, metadata in (("a", a), ("b", b)):
            if metadata is None:
                continue
            lang = self._get(metadata, "language")
            normalized = self.normalize_language(lang)
            if normalized is None:
                issues.append(self._issue(
                    "CONTRACT_LANGUAGE_MISSING_OR_UNSUPPORTED",
                    f"sample_{endpoint} has missing or unsupported language: {lang!r}",
                    pair_id, f"sample_{endpoint}_language",
                ))
                continue
            expected = self.normalize_language(self.config.expected_language)
            if self.config.expected_language and expected is None:
                issues.append(self._issue(
                    "CONTRACT_CONFIG_LANGUAGE_UNSUPPORTED",
                    f"Configured expected_language is unsupported: {self.config.expected_language!r}",
                    pair_id, "expected_language",
                ))
            elif expected and normalized != expected:
                issues.append(self._issue(
                    "CONTRACT_LANGUAGE_DATASET_MISMATCH",
                    f"sample_{endpoint} language {normalized} does not match configured language {expected}",
                    pair_id, f"sample_{endpoint}_language",
                ))

        if a is not None and b is not None:
            lang_a = self.normalize_language(self._get(a, "language"))
            lang_b = self.normalize_language(self._get(b, "language"))
            if lang_a is not None and lang_b is not None and lang_a != lang_b:
                issues.append(self._issue(
                    "CONTRACT_CROSS_LANGUAGE_PAIR",
                    f"Pair endpoints have different languages: {lang_a} vs {lang_b}",
                    pair_id, "language",
                ))
            if pair_language is not None:
                for endpoint, language in (("a", lang_a), ("b", lang_b)):
                    if language is not None and language != pair_language:
                        issues.append(self._issue(
                            "CONTRACT_PAIR_LANGUAGE_MISMATCH",
                            f"Pair language {pair_language} does not match "
                            f"sample_{endpoint} language {language}",
                            pair_id, "language",
                        ))

            datasets_a = self._dataset_names(a)
            datasets_b = self._dataset_names(b)
            configured = self.config.dataset_name
            if configured:
                for endpoint, memberships in (("a", datasets_a), ("b", datasets_b)):
                    if configured not in memberships:
                        issues.append(self._issue(
                            "CONTRACT_DATASET_CONTEXT_MISMATCH",
                            f"sample_{endpoint} is not registered in configured dataset {configured!r}",
                            pair_id, f"sample_{endpoint}_dataset",
                        ))
            if datasets_a and datasets_b and not (datasets_a & datasets_b):
                issues.append(self._issue(
                    "CONTRACT_CROSS_DATASET_PAIR",
                    f"Pair endpoints have disjoint dataset memberships: {sorted(datasets_a)} vs {sorted(datasets_b)}",
                    pair_id, "dataset",
                ))

        return PairValidationResult(pair_id=pair_id, issues=tuple(issues))

    def validate_batch(self,
        pairs: Sequence[Any],
        samples: Mapping[str, Any],
    ) -> PairValidationReport:
        """Validate batch and return a standard report."""
        by_id: dict[str, list[PairValidationIssue]] = defaultdict(list)

        for pair in pairs:
            result = self.validate_pair(pair, samples)
            by_id[result.pair_id].extend(result.issues)

        results = [
            PairValidationResult(
                pair_id=pid,
                issues=tuple(issues),
            )
            for pid, issues in sorted(by_id.items())
        ]

        return PairValidationReport.from_results(
            results,
            validator_version=self.config.validator_version,
        )
