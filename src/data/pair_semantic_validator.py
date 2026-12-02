# from __future__ import annotations

# from collections import defaultdict
# from collections.abc import Mapping, Sequence
# from dataclasses import dataclass
# from typing import Any

# from src.data.pair_validation_models import (
#     PairValidationIssue,
#     PairValidationReport,
#     PairValidationResult,
#     ValidationSeverity,
# )


# APPROVED_TRANSFORMATIONS = {
#     "formatting",
#     "whitespace",
#     "comments",
#     "scope_aware_local_variable_renaming",
#     "safe_function_local_identifier_renaming",
# }

# TRANSFORMATION_ALIASES = {
#     "format": "formatting",
#     "formatting": "formatting",
#     "whitespace": "whitespace",
#     "comment": "comments",
#     "comments": "comments",
#     "scope_aware_local_variable_renaming":
#         "scope_aware_local_variable_renaming",
#     "safe_function_local_identifier_renaming":
#         "safe_function_local_identifier_renaming",
# }

# PASS_STATUSES = {"PASS", "PASSED", "SUCCESS", "ACCEPTED"}


# @dataclass(frozen=True)
# class PairSemanticValidationConfig:
#     validator_version: str = "1.0.0"


# class PairSemanticValidator:
#     """
#     Semantic validation for positive and negative pairs.

#     Positive:
#       - same lineage
#       - original + validated variant
#       - approved transformation
#       - matching split

#     Negative:
#       - originals only
#       - cross-problem
#       - cross-lineage
#       - no known duplicate group
#       - successful screening evidence
#       - matching split

#     This validator does not perform similarity calculations itself.
#     """

#     def __init__(
#         self,
#         config: PairSemanticValidationConfig | None = None,
#     ) -> None:
#         self.config = config or PairSemanticValidationConfig()

#     @staticmethod
#     def _get(record: Any, key: str, default=None):
#         if isinstance(record, Mapping):
#             return record.get(key, default)
#         return getattr(record, key, default)

#     @classmethod
#     def _text(cls, record: Any, key: str):
#         value = cls._get(record, key)
#         return value if isinstance(value, str) else None

#     @classmethod
#     def _split(cls, record: Any):
#         value = cls._get(record, "split")
#         if hasattr(value, "value"):
#             value = value.value
#         return value

#     @classmethod
#     def _source_id(cls, sample: Any, sample_id: str):
#         source_id = cls._get(sample, "source_id")
#         if source_id is not None:
#             return source_id

#         original_id = cls._get(sample, "original_sample_id")
#         if original_id is not None:
#             return original_id

#         return sample_id

#     @classmethod
#     def _is_variant(cls, sample: Any, sample_id: str, variants: Mapping):
#         if sample_id in variants:
#             return True

#         original_sample_id = cls._get(sample, "original_sample_id")
#         if original_sample_id is not None:
#             return True

#         sample_type = cls._get(sample, "sample_type")
#         if isinstance(sample_type, str) and sample_type.lower() == "variant":
#             return True

#         return False

#     @classmethod
#     def _variant_record(cls, variants: Mapping, sample_id: str):
#         return variants.get(sample_id)

#     @staticmethod
#     def _canonical_pair_key(sample_a_id: str, sample_b_id: str):
#         return tuple(sorted((sample_a_id, sample_b_id)))

#     @staticmethod
#     def _issue(
#         rule_id: str,
#         message: str,
#         pair_id: str,
#         field: str | None = None,
#         details: tuple[tuple[str, str], ...] = (),
#     ):
#         return PairValidationIssue(
#             rule_id=rule_id,
#             severity=ValidationSeverity.ERROR,
#             message=message,
#             pair_id=pair_id,
#             field=field,
#             details=details,
#         )

#     # ---------------------------------------------------------
#     # Positive validation
#     # ---------------------------------------------------------

#     def _validate_positive(
#         self,
#         pair: Any,
#         pair_id: str,
#         samples: Mapping,
#         variants: Mapping,
#     ) -> list[PairValidationIssue]:
#         issues = []

#         sample_a_id = self._text(pair, "sample_a_id")
#         sample_b_id = self._text(pair, "sample_b_id")

#         if not sample_a_id or not sample_b_id:
#             return issues

#         sample_a = samples.get(sample_a_id)
#         sample_b = samples.get(sample_b_id)

#         if sample_a is None or sample_b is None:
#             return issues

#         variant_a = self._is_variant(sample_a, sample_a_id, variants)
#         variant_b = self._is_variant(sample_b, sample_b_id, variants)

#         if variant_a == variant_b:
#             issues.append(
#                 self._issue(
#                     "POSITIVE_ORIGINAL_VARIANT_ROLE",
#                     "Positive pair must contain exactly one original and one variant",
#                     pair_id,
#                 )
#             )
#             return issues

#         original_id = sample_b_id if variant_a else sample_a_id
#         variant_id = sample_a_id if variant_a else sample_b_id

#         original_sample = sample_b if variant_a else sample_a
#         variant_sample = sample_a if variant_a else sample_b

#         original_source = self._source_id(original_sample, original_id)
#         variant_source = self._source_id(variant_sample, variant_id)

#         if original_source != variant_source:
#             issues.append(
#                 self._issue(
#                     "POSITIVE_LINEAGE_MISMATCH",
#                     "Positive pair samples do not share the same source lineage",
#                     pair_id,
#                 )
#             )

#         variant_record = self._variant_record(variants, variant_id)

#         if variant_record is None:
#             issues.append(
#                 self._issue(
#                     "POSITIVE_VARIANT_RECORD_MISSING",
#                     "Variant registry record is missing",
#                     pair_id,
#                 )
#             )
#             return issues

#         registry_original_id = self._get(
#             variant_record, "original_sample_id"
#         )

#         if registry_original_id != original_id:
#             issues.append(
#                 self._issue(
#                     "POSITIVE_VARIANT_ORIGINAL_MISMATCH",
#                     "Variant registry does not point to the paired original sample",
#                     pair_id,
#                 )
#             )

#         # Transformation metadata validation
#         transformation = self._get(
#             variant_record, "transformation_type"
#         )

#         if not isinstance(transformation, str) or not transformation.strip():
#             issues.append(
#                 self._issue(
#                     "POSITIVE_TRANSFORMATION_MISSING",
#                     "Variant transformation metadata is missing",
#                     pair_id,
#                 )
#             )
#         else:
#             normalized_transformation = TRANSFORMATION_ALIASES.get(
#                 transformation.strip().lower()
#             )

#             if normalized_transformation not in APPROVED_TRANSFORMATIONS:
#                 issues.append(
#                     self._issue(
#                         "POSITIVE_TRANSFORMATION_UNAPPROVED",
#                         f"Unapproved transformation: {transformation}",
#                         pair_id,
#                     )
#                 )

#         # Validation status: must have passed variant validation
#         validation_status = self._get(
#             variant_record, "validation_status"
#         )

#         if validation_status is None:
#             validation_status = self._get(
#                 variant_record, "status"
#             )

#         if isinstance(validation_status, str):
#             validation_status = validation_status.upper()

#         if validation_status not in PASS_STATUSES:
#             issues.append(
#                 self._issue(
#                     "POSITIVE_VARIANT_VALIDATION_FAILED",
#                     "Variant does not have a successful validation status",
#                     pair_id,
#                 )
#             )

#         # Variant and original must belong to the same split
#         original_split = self._split(original_sample)
#         variant_split = self._split(variant_sample)
#         pair_split = self._split(pair)

#         if (
#             original_split is not None
#             and variant_split is not None
#             and original_split != variant_split
#         ):
#             issues.append(
#                 self._issue(
#                     "POSITIVE_SPLIT_MISMATCH",
#                     "Original and variant belong to different splits",
#                     pair_id,
#                 )
#             )

#         if (
#             pair_split is not None
#             and original_split is not None
#             and pair_split != original_split
#         ):
#             issues.append(
#                 self._issue(
#                     "POSITIVE_PAIR_SPLIT_MISMATCH",
#                     "Positive pair split does not match its original source",
#                     pair_id,
#                 )
#             )

#         return issues

#     # ---------------------------------------------------------
#     # Negative validation
#     # ---------------------------------------------------------

#     def _validate_negative(
#         self,
#         pair: Any,
#         pair_id: str,
#         samples: Mapping,
#         variants: Mapping,
#         screening_records: Mapping,
#         duplicate_groups: Mapping,
#     ) -> list[PairValidationIssue]:
#         issues = []

#         sample_a_id = self._text(pair, "sample_a_id")
#         sample_b_id = self._text(pair, "sample_b_id")

#         if not sample_a_id or not sample_b_id:
#             return issues

#         sample_a = samples.get(sample_a_id)
#         sample_b = samples.get(sample_b_id)

#         if sample_a is None or sample_b is None:
#             return issues

#         # Must use originals only
#         if self._is_variant(sample_a, sample_a_id, variants):
#             issues.append(
#                 self._issue(
#                     "NEGATIVE_VARIANT_ENDPOINT",
#                     "Negative pair cannot contain generated variants",
#                     pair_id,
#                     "sample_a_id",
#                 )
#             )

#         if self._is_variant(sample_b, sample_b_id, variants):
#             issues.append(
#                 self._issue(
#                     "NEGATIVE_VARIANT_ENDPOINT",
#                     "Negative pair cannot contain generated variants",
#                     pair_id,
#                     "sample_b_id",
#                 )
#             )

#         problem_a = self._get(sample_a, "problem_id")
#         problem_b = self._get(sample_b, "problem_id")

#         if problem_a is not None and problem_b is not None:
#             if str(problem_a) == str(problem_b):
#                 issues.append(
#                     self._issue(
#                         "NEGATIVE_SAME_PROBLEM",
#                         "Negative pair samples must belong to different problems",
#                         pair_id,
#                     )
#                 )

#         source_a = self._source_id(sample_a, sample_a_id)
#         source_b = self._source_id(sample_b, sample_b_id)

#         if source_a == source_b:
#             issues.append(
#                 self._issue(
#                     "NEGATIVE_SAME_LINEAGE",
#                     "Negative pair samples belong to the same source lineage",
#                     pair_id,
#                 )
#             )

#         # Duplicate group lookup supports sample -> group mapping
#         duplicate_group_a = duplicate_groups.get(sample_a_id)
#         duplicate_group_b = duplicate_groups.get(sample_b_id)

#         if (
#             duplicate_group_a is not None
#             and duplicate_group_a == duplicate_group_b
#         ):
#             issues.append(
#                 self._issue(
#                     "NEGATIVE_KNOWN_DUPLICATE",
#                     "Negative pair endpoints belong to the same known duplicate group",
#                     pair_id,
#                 )
#             )

#         # Screening evidence is keyed by canonical sample pair
#         canonical_key = self._canonical_pair_key(
#             sample_a_id, sample_b_id
#         )

#         screening_record = screening_records.get(canonical_key)

#         if screening_record is None:
#             # Also support a pair_id-keyed screening record.
#             screening_record = screening_records.get(pair_id)

#         if screening_record is None:
#             issues.append(
#                 self._issue(
#                     "NEGATIVE_SCREENING_RECORD_MISSING",
#                     "Negative pair has no traceable similarity screening record",
#                     pair_id,
#                 )
#             )
#         else:
#             screening_status = self._get(
#                 screening_record, "status"
#             )

#             if screening_status is None:
#                 screening_status = self._get(
#                     screening_record, "screening_status"
#             )

#             if isinstance(screening_status, str):
#                 screening_status = screening_status.upper()

#             if screening_status not in PASS_STATUSES:
#                 issues.append(
#                     self._issue(
#                         "NEGATIVE_SCREENING_NOT_PASSED",
#                         "Similarity screening was not successful",
#                         pair_id,
#                     )
#                 )

#             # Require screening traceability
#             screening_method = self._get(
#                 screening_record, "method"
#             )

#             if screening_method is None:
#                 screening_method = self._get(
#                     screening_record, "screening_method"
#                 )

#             if not isinstance(screening_method, str) or not screening_method.strip():
#                 issues.append(
#                     self._issue(
#                         "NEGATIVE_SCREENING_METHOD_MISSING",
#                         "Screening record does not identify its screening method",
#                         pair_id,
#                     )
#                 )

#         # Both samples must be in the same split, and pair must match it
#         split_a = self._split(sample_a)
#         split_b = self._split(sample_b)
#         pair_split = self._split(pair)

#         if (
#             split_a is not None
#             and split_b is not None
#             and split_a != split_b
#         ):
#             issues.append(
#                 self._issue(
#                     "NEGATIVE_SPLIT_MISMATCH",
#                     "Negative pair endpoints belong to different splits",
#                     pair_id,
#                 )
#             )

#         if (
#             pair_split is not None
#             and split_a is not None
#             and pair_split != split_a
#         ):
#             issues.append(
#                 self._issue(
#                     "NEGATIVE_PAIR_SPLIT_MISMATCH",
#                     "Negative pair split does not match sample metadata",
#                     pair_id,
#                 )
#             )

#         return issues

#     # ---------------------------------------------------------
#     # Public API
#     # ---------------------------------------------------------

#     def validate_pair(
#         self,
#         pair: Any,
#         samples: Mapping,
#         variants: Mapping,
#         screening_records: Mapping | None = None,
#         duplicate_groups: Mapping | None = None,
#     ) -> PairValidationResult:
#         screening_records = screening_records or {}
#         duplicate_groups = duplicate_groups or {}

#         pair_id = self._text(pair, "pair_id") or "__invalid_pair_id__"
#         pair_type = self._text(pair, "pair_type")

#         issues = []

#         if pair_type == "positive":
#             issues.extend(
#                 self._validate_positive(
#                     pair,
#                 pair_id,
#                     samples,
#                     variants,
#                 )
#             )
#         elif pair_type == "negative":
#             issues.extend(
#                 self._validate_negative(
#                     pair,
#                 pair_id,
#                 samples,
#                 variants,
#                 screening_records,
#                 duplicate_groups,
#             )
#             )
#         else:
#             issues.append(
#                 self._issue(
#                     "SEMANTIC_UNKNOWN_PAIR_TYPE",
#                     "Cannot perform semantic validation for unknown pair_type",
#                     pair_id,
#                     "pair_type",
#                 )
#             )

#         return PairValidationResult(
#             pair_id=pair_id,
#             issues=tuple(issues),
#         )

#     def validate_batch(
#         self,
#         pairs: Sequence,
#         samples: Mapping,
#         variants: Mapping,
#         screening_records: Mapping | None = None,
#         duplicate_groups: Mapping | None = None,
#     ) -> PairValidationReport:
#         screening_records = screening_records or {}
#         duplicate_groups = duplicate_groups or {}

#         aggregated: dict[str, list[PairValidationIssue]] = defaultdict(list)
#         seen_pair_ids: set[str] = set()

#         for pair in pairs:
#             result = self.validate_pair(
#                 pair,
#                 samples,
#                 variants,
#                 screening_records,
#                 duplicate_groups,
#             )

#             aggregated[result.pair_id].extend(result.issues)

#             if result.pair_id in seen_pair_ids:
#                 aggregated[result.pair_id].append(
#                     self._issue(
#                         "SEMANTIC_DUPLICATE_PAIR_ID",
#                         "Duplicate pair_id in semantic validation batch",
#                         result.pair_id,
#                     )
#                 )

#             seen_pair_ids.add(result.pair_id)

#         results = [
#             PairValidationResult(
#                 pair_id=pair_id,
#                 issues=tuple(issues),
#             )
#             for pair_id, issues in aggregated.items()
#         ]

#         return PairValidationReport.from_results(
#             results,
#             validator_version=self.config.validator_version,
#         )

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from math import isfinite
from typing import Any

from src.data.pair_validation_models import (
    PairValidationIssue,
    PairValidationReport,
    PairValidationResult,
    ValidationSeverity,
)



APPROVED_TRANSFORMATIONS = {
    "formatting", "whitespace", "comments",
    "scope_aware_local_variable_renaming",
    "safe_function_local_identifier_renaming",
}
TRANSFORMATION_ALIASES = {
    "format": "formatting", "formatting": "formatting",
    "whitespace": "whitespace", "comment": "comments", "comments": "comments",
    "scope_aware_local_variable_renaming": "scope_aware_local_variable_renaming",
    "safe_function_local_identifier_renaming": "safe_function_local_identifier_renaming",
}
PASS_STATUSES = {"PASS", "PASSED", "SUCCESS", "ACCEPTED"}
SUPPORTED_COMPARISONS = {"<=", "<", ">=", ">", "=="}
SCREENING_EVIDENCE_FIELDS = {
    "pair_id", "sample_a_id", "sample_b_id", "method", "version",
    "score", "threshold", "comparison", "outcome", "status",
}



@dataclass(frozen=True)
class PairSemanticValidationConfig:
    validator_version: str = "1.1.0"
    # Method -> approved version strings. Empty configuration intentionally fails closed.
    approved_screening_versions: Mapping[str, frozenset[str]] = field(default_factory=dict)



class PairSemanticValidator:
    """Fail-closed semantic validation for positive/negative pairs.



    Screening evidence contract for negative pairs:
      pair_id, sample_a_id, sample_b_id, method, version, score, threshold,
      comparison, outcome, status. Evidence is indexed by canonical endpoint pair;
      pair_id fallback lookup is deliberately unsupported.
    """
    def __init__(self, config: PairSemanticValidationConfig | None = None):
        self.config = config or PairSemanticValidationConfig()



    @staticmethod
    def _get(record: Any, key: str, default=None):
        if isinstance(record, Mapping):
            return record.get(key, default)
        return getattr(record, key, default)



    @classmethod
    def _text(cls, record: Any, key: str):
        value = cls._get(record, key)
        return value if isinstance(value, str) else None



    @classmethod
    def _split(cls, record: Any):
        value = cls._get(record, "split")
        if hasattr(value, "value"):
            value = value.value
        return value



    @classmethod
    def _source_id(cls, sample: Any):
        return cls._get(sample, "source_id")



    @classmethod
    def _is_variant(cls, sample: Any, sample_id: str, variants: Mapping):
        return (
            sample_id in variants
            or cls._get(sample, "original_sample_id") is not None
            or (isinstance(cls._get(sample, "sample_type"), str)
                and cls._get(sample, "sample_type").lower() == "variant")
        )



    @staticmethod
    def _canonical_pair_key(sample_a_id: str, sample_b_id: str):
        return tuple(sorted((sample_a_id, sample_b_id)))



    @staticmethod
    def _issue(rule_id: str, message: str, pair_id: str,
               field: str | None = None, details=()):
        return PairValidationIssue(
            rule_id=rule_id, severity=ValidationSeverity.ERROR, message=message,
            pair_id=pair_id, field=field, details=tuple(details),
        )



    def _validate_pair_header(self, pair: Any, pair_id: str) -> list[PairValidationIssue]:
        issues = []
        raw_id = self._get(pair, "pair_id")
        if not isinstance(raw_id, str) or not raw_id.strip():
            issues.append(self._issue("SEMANTIC_PAIR_ID_INVALID", "pair_id is missing or malformed", pair_id, "pair_id"))
        a = self._get(pair, "sample_a_id")
        b = self._get(pair, "sample_b_id")
        if not isinstance(a, str) or not a.strip():
            issues.append(self._issue("SEMANTIC_ENDPOINT_INVALID", "sample_a_id is missing or malformed", pair_id, "sample_a_id"))
        if not isinstance(b, str) or not b.strip():
            issues.append(self._issue("SEMANTIC_ENDPOINT_INVALID", "sample_b_id is missing or malformed", pair_id, "sample_b_id"))
        if isinstance(a, str) and isinstance(b, str) and a == b:
            issues.append(self._issue("SEMANTIC_SELF_PAIR", "Pair endpoints must be different samples", pair_id))
        label = self._get(pair, "label")
        pair_type = self._get(pair, "pair_type")
        # bool is a subclass of int in Python; reject it explicitly.
        label_is_integer = isinstance(label, int) and not isinstance(label, bool)
        if pair_type == "positive" and (not label_is_integer or label != 1):
            issues.append(self._issue("SEMANTIC_LABEL_TYPE_MISMATCH", "Positive pair must have integer label 1", pair_id, "label"))
        if pair_type == "negative" and (not label_is_integer or label != 0):
            issues.append(self._issue("SEMANTIC_LABEL_TYPE_MISMATCH", "Negative pair must have integer label 0", pair_id, "label"))
        return issues



    def _validate_positive(self, pair: Any, pair_id: str, samples: Mapping, variants: Mapping) -> list[PairValidationIssue]:
        issues = []
        a_id, b_id = self._text(pair, "sample_a_id"), self._text(pair, "sample_b_id")
        if not a_id or not b_id:
            return [self._issue("POSITIVE_ENDPOINT_MISSING", "Positive pair endpoints are required", pair_id)]
        a, b = samples.get(a_id), samples.get(b_id)
        if a is None or b is None:
            missing = [sid for sid, sample in ((a_id, a), (b_id, b)) if sample is None]
            return [self._issue("POSITIVE_SAMPLE_MISSING", "Positive pair references unknown sample(s)", pair_id, details=(("missing_sample_ids", ",".join(missing)),))]
        va, vb = self._is_variant(a, a_id, variants), self._is_variant(b, b_id, variants)
        if va == vb:
            issues.append(self._issue("POSITIVE_ORIGINAL_VARIANT_ROLE", "Positive pair must contain exactly one original and one variant", pair_id))
            return issues
        original_id, variant_id = (b_id, a_id) if va else (a_id, b_id)
        original, variant = (b, a) if va else (a, b)
        original_source_id = self._source_id(original)
        variant_source_id = self._source_id(variant)
        if (
            not isinstance(original_source_id, str)
            or not original_source_id.strip()
            or not isinstance(variant_source_id, str)
            or not variant_source_id.strip()
        ):
            issues.append(self._issue("POSITIVE_SOURCE_ID_MISSING", "Original and variant require explicit source_id lineage metadata", pair_id))
        elif variant_source_id == original_id:
            issues.append(self._issue("POSITIVE_SOURCE_ID_CONFLATED", "Variant source_id must remain distinct from original_sample_id", pair_id))
        elif original_source_id != variant_source_id:
            issues.append(self._issue("POSITIVE_LINEAGE_MISMATCH", "Positive pair samples do not share the same source lineage", pair_id))
        variant_record = variants.get(variant_id)
        if variant_record is None:
            issues.append(self._issue("POSITIVE_VARIANT_RECORD_MISSING", "Variant registry record is missing", pair_id))
            return issues
        if self._get(variant_record, "original_sample_id") != original_id:
            issues.append(self._issue("POSITIVE_VARIANT_ORIGINAL_MISMATCH", "Variant registry does not point to the paired original sample", pair_id))
        transformation = self._get(variant_record, "transformation_type")
        if not isinstance(transformation, str) or not transformation.strip():
            issues.append(self._issue("POSITIVE_TRANSFORMATION_MISSING", "Variant transformation metadata is missing", pair_id))
        elif TRANSFORMATION_ALIASES.get(transformation.strip().lower()) not in APPROVED_TRANSFORMATIONS:
            issues.append(self._issue("POSITIVE_TRANSFORMATION_UNAPPROVED", f"Unapproved transformation: {transformation}", pair_id))
        status = self._get(variant_record, "validation_status")
        if status is None:
            status = self._get(variant_record, "status")
        if isinstance(status, str):
            status = status.upper()
        if status not in PASS_STATUSES:
            issues.append(self._issue("POSITIVE_VARIANT_VALIDATION_FAILED", "Variant does not have a successful validation status", pair_id))
        split_o, split_v, split_pair = self._split(original), self._split(variant), self._split(pair)
        if not isinstance(split_o, str) or not split_o.strip() or not isinstance(split_v, str) or not split_v.strip():
            issues.append(self._issue("POSITIVE_SPLIT_MISSING", "Original and variant split metadata are required", pair_id))
        elif split_o != split_v:
            issues.append(self._issue("POSITIVE_SPLIT_MISMATCH", "Original and variant belong to different splits", pair_id))
        if not isinstance(split_pair, str) or not split_pair.strip():
            issues.append(self._issue("POSITIVE_PAIR_SPLIT_MISSING", "Pair split metadata is required", pair_id))
        elif isinstance(split_o, str) and split_pair != split_o:
            issues.append(self._issue("POSITIVE_PAIR_SPLIT_MISMATCH", "Positive pair split does not match its original source", pair_id))
        return issues



    @staticmethod
    def _comparison_passes(score: float, threshold: float, comparison: str) -> bool:
        if comparison == "<=": return score <= threshold
        if comparison == "<": return score < threshold
        if comparison == ">=": return score >= threshold
        if comparison == ">": return score > threshold
        if comparison == "==": return score == threshold
        return False



    def _validate_screening_evidence(self, record: Any, pair_id: str, a_id: str, b_id: str) -> list[PairValidationIssue]:
        issues = []
        if not isinstance(record, Mapping):
            return [self._issue("NEGATIVE_SCREENING_MALFORMED", "Screening evidence must be a mapping", pair_id)]
        missing = sorted(field for field in SCREENING_EVIDENCE_FIELDS if field not in record)
        if missing:
            issues.append(self._issue("NEGATIVE_SCREENING_FIELDS_MISSING", "Screening evidence is missing required fields", pair_id, details=(("missing_fields", ",".join(missing)),)))
        ev_pair_id = record.get("pair_id")
        if not isinstance(ev_pair_id, str) or ev_pair_id != pair_id:
            issues.append(self._issue("NEGATIVE_SCREENING_PAIR_ID_MISMATCH", "Screening evidence pair_id does not match the validated pair", pair_id, "pair_id"))
        ev_a, ev_b = record.get("sample_a_id"), record.get("sample_b_id")
        if not isinstance(ev_a, str) or not isinstance(ev_b, str) or not ev_a.strip() or not ev_b.strip():
            issues.append(self._issue("NEGATIVE_SCREENING_ENDPOINTS_INVALID", "Evidence endpoints are missing or malformed", pair_id))
        elif self._canonical_pair_key(ev_a, ev_b) != self._canonical_pair_key(a_id, b_id):
            issues.append(self._issue("NEGATIVE_SCREENING_ENDPOINT_MISMATCH", "Evidence endpoints do not match the pair being validated", pair_id))
        method, version = record.get("method"), record.get("version")
        if not isinstance(method, str) or not method.strip():
            issues.append(self._issue("NEGATIVE_SCREENING_METHOD_MISSING", "Screening method is missing", pair_id, "method"))
        if not isinstance(version, str) or not version.strip():
            issues.append(self._issue("NEGATIVE_SCREENING_VERSION_MISSING", "Screening method version is missing", pair_id, "version"))
        elif isinstance(method, str) and method in self.config.approved_screening_versions:
            allowed = self.config.approved_screening_versions[method]
            if version not in allowed:
                issues.append(self._issue("NEGATIVE_SCREENING_VERSION_STALE", "Screening method version is not approved/current", pair_id, "version"))
        elif isinstance(method, str) and method.strip():
            issues.append(self._issue("NEGATIVE_SCREENING_METHOD_UNAPPROVED", "Screening method has no approved version configured", pair_id, "method"))
        score, threshold = record.get("score"), record.get("threshold")
        numeric_ok = True
        for field_name, value in (("score", score), ("threshold", threshold)):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(float(value)):
                numeric_ok = False
                issues.append(self._issue("NEGATIVE_SCREENING_NUMERIC_INVALID", f"Evidence {field_name} must be finite numeric", pair_id, field_name))
        comparison = record.get("comparison")
        if not isinstance(comparison, str) or comparison not in SUPPORTED_COMPARISONS:
            numeric_ok = False
            issues.append(self._issue("NEGATIVE_SCREENING_COMPARISON_INVALID", "Evidence comparison operator is unsupported or malformed", pair_id, "comparison"))
        outcome = record.get("outcome")
        if not isinstance(outcome, str) or outcome.upper() not in {"PASS", "FAIL"}:
            numeric_ok = False
            issues.append(self._issue("NEGATIVE_SCREENING_OUTCOME_INVALID", "Evidence outcome must be PASS or FAIL", pair_id, "outcome"))
        status = record.get("status")
        if not isinstance(status, str) or status.upper() not in PASS_STATUSES:
            issues.append(self._issue("NEGATIVE_SCREENING_NOT_PASSED", "Screening execution status was not successful", pair_id, "status"))
        if numeric_ok:
            expected_pass = self._comparison_passes(float(score), float(threshold), comparison)
            expected_outcome = "PASS" if expected_pass else "FAIL"
            if outcome.upper() != expected_outcome:
                issues.append(self._issue("NEGATIVE_SCREENING_OUTCOME_INCONSISTENT", "Outcome contradicts score/threshold/comparison", pair_id, "outcome"))
            if outcome.upper() != "PASS":
                issues.append(self._issue("NEGATIVE_SCREENING_REJECTED", "Screening decision did not pass the configured threshold", pair_id, "outcome"))
        return issues



    def _validate_negative(self, pair: Any, pair_id: str, samples: Mapping, variants: Mapping,
                          screening_records: Mapping, duplicate_groups: Mapping) -> list[PairValidationIssue]:
        issues = []
        a_id, b_id = self._text(pair, "sample_a_id"), self._text(pair, "sample_b_id")
        if not a_id or not b_id:
            return [self._issue("NEGATIVE_ENDPOINT_MISSING", "Negative pair endpoints are required", pair_id)]
        a, b = samples.get(a_id), samples.get(b_id)
        if a is None or b is None:
            missing = [sid for sid, sample in ((a_id, a), (b_id, b)) if sample is None]
            return [self._issue("NEGATIVE_SAMPLE_MISSING", "Negative pair references unknown sample(s)", pair_id, details=(("missing_sample_ids", ",".join(missing)),))]
        if self._is_variant(a, a_id, variants):
            issues.append(self._issue("NEGATIVE_VARIANT_ENDPOINT", "Negative pair cannot contain generated variants", pair_id, "sample_a_id"))
        if self._is_variant(b, b_id, variants):
            issues.append(self._issue("NEGATIVE_VARIANT_ENDPOINT", "Negative pair cannot contain generated variants", pair_id, "sample_b_id"))
        problem_a, problem_b = self._get(a, "problem_id"), self._get(b, "problem_id")
        if not isinstance(problem_a, (str, int)) or not str(problem_a).strip() or not isinstance(problem_b, (str, int)) or not str(problem_b).strip():
            issues.append(self._issue("NEGATIVE_PROBLEM_ID_MISSING", "Both negative endpoints require problem_id metadata", pair_id))
        elif str(problem_a) == str(problem_b):
            issues.append(self._issue("NEGATIVE_SAME_PROBLEM", "Negative pair samples must belong to different problems", pair_id))
        source_a_id = self._source_id(a)
        source_b_id = self._source_id(b)
        if (
            not isinstance(source_a_id, str)
            or not source_a_id.strip()
            or not isinstance(source_b_id, str)
            or not source_b_id.strip()
        ):
            issues.append(self._issue("SOURCE_ID_MISSING", "Both sample endpoints require explicit source_id lineage metadata", pair_id))
        elif source_a_id == source_b_id:
            issues.append(self._issue("NEGATIVE_SAME_LINEAGE", "Negative pair samples belong to the same source lineage", pair_id))
        group_a, group_b = duplicate_groups.get(a_id), duplicate_groups.get(b_id)
        if group_a is not None and group_a == group_b:
            issues.append(self._issue("NEGATIVE_KNOWN_DUPLICATE", "Negative pair endpoints belong to the same known duplicate group", pair_id))
        canonical = self._canonical_pair_key(a_id, b_id)
        evidence = screening_records.get(canonical)
        if evidence is None:
            issues.append(self._issue("NEGATIVE_SCREENING_RECORD_MISSING", "Negative pair has no canonical-endpoint screening evidence", pair_id))
        else:
            issues.extend(self._validate_screening_evidence(evidence, pair_id, a_id, b_id))
        split_a, split_b, pair_split = self._split(a), self._split(b), self._split(pair)
        if not isinstance(split_a, str) or not split_a.strip() or not isinstance(split_b, str) or not split_b.strip():
            issues.append(self._issue("NEGATIVE_SPLIT_MISSING", "Both negative endpoint split metadata are required", pair_id))
        elif split_a != split_b:
            issues.append(self._issue("NEGATIVE_SPLIT_MISMATCH", "Negative pair endpoints belong to different splits", pair_id))
        if not isinstance(pair_split, str) or not pair_split.strip():
            issues.append(self._issue("NEGATIVE_PAIR_SPLIT_MISSING", "Negative pair split metadata is required", pair_id))
        elif isinstance(split_a, str) and pair_split != split_a:
            issues.append(self._issue("NEGATIVE_PAIR_SPLIT_MISMATCH", "Negative pair split does not match sample metadata", pair_id))
        return issues



    def validate_pair(self, pair: Any, samples: Mapping, variants: Mapping,
                      screening_records: Mapping | None = None,
                      duplicate_groups: Mapping | None = None) -> PairValidationResult:
        screening_records = screening_records or {}
        duplicate_groups = duplicate_groups or {}
        pair_id = self._text(pair, "pair_id")
        result_id = pair_id if isinstance(pair_id, str) and pair_id.strip() else "__invalid_pair_id__"
        pair_type = self._text(pair, "pair_type")
        issues = self._validate_pair_header(pair, result_id)
        if pair_type == "positive":
            issues.extend(self._validate_positive(pair, result_id, samples, variants))
        elif pair_type == "negative":
            issues.extend(self._validate_negative(pair, result_id, samples, variants, screening_records, duplicate_groups))
        else:
            issues.append(self._issue("SEMANTIC_UNKNOWN_PAIR_TYPE", "Cannot perform semantic validation for unknown pair_type", result_id, "pair_type"))
        return PairValidationResult(pair_id=result_id, issues=tuple(issues))



    def validate_batch(self, pairs: Sequence, samples: Mapping, variants: Mapping,
                       screening_records: Mapping | None = None,
                       duplicate_groups: Mapping | None = None) -> PairValidationReport:
        screening_records = screening_records or {}
        duplicate_groups = duplicate_groups or {}
        aggregated: dict[str, list[PairValidationIssue]] = defaultdict(list)
        seen_pair_ids: set[str] = set()
        for pair in pairs:
            result = self.validate_pair(pair, samples, variants, screening_records, duplicate_groups)
            aggregated[result.pair_id].extend(result.issues)
            if result.pair_id in seen_pair_ids:
                aggregated[result.pair_id].append(self._issue("SEMANTIC_DUPLICATE_PAIR_ID", "Duplicate pair_id in semantic validation batch", result.pair_id))
            seen_pair_ids.add(result.pair_id)
        results = [PairValidationResult(pair_id=pid, issues=tuple(items)) for pid, items in aggregated.items()]
        return PairValidationReport.from_results(results, validator_version=self.config.validator_version)
