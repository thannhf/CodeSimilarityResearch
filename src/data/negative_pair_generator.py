from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Callable, Iterable

from src.data.negative_pair_metadata_adapter import (
    NegativePairMetadataError,
    normalize_negative_pair_metadata,
)
from src.data.pair_models import PairRecord, PairSplit, PairType


SimilarityScreener = Callable[[Any, Any], bool]


@dataclass(frozen=True)
class NegativePairRejection:
    anchor_id: str
    candidate_id: str
    reason: str


@dataclass
class NegativePairGenerationResult:
    pairs: list[PairRecord] = field(default_factory=list)
    candidates_seen: int = 0
    candidates_eligible: int = 0
    candidates_rejected: int = 0
    rejections: list[NegativePairRejection] = field(default_factory=list)

    @property
    def pairs_generated(self) -> int:
        return len(self.pairs)


class NegativePairGenerator:
    """Generate fail-closed cross-problem negative pairs."""

    def __init__(
        self,
        similarity_screener: SimilarityScreener,
    ) -> None:
        if not callable(similarity_screener):
            raise TypeError("similarity_screener must be callable.")

        self.similarity_screener = similarity_screener

    # =========================
    # Utilities
    # =========================

    @staticmethod
    def create_pair_id(
        sample_a_id: str,
        sample_b_id: str,
    ) -> str:
        canonical_ids = sorted((sample_a_id, sample_b_id))
        payload = "\x1f".join(canonical_ids).encode("utf-8")
        digest = hashlib.sha256(payload).hexdigest()
        return f"pair_{digest}"

    @staticmethod
    def _reject(
        result: NegativePairGenerationResult,
        anchor_id: str,
        candidate_id: str,
        reason: str,
    ) -> None:
        result.candidates_rejected += 1
        result.rejections.append(
            NegativePairRejection(
                anchor_id=anchor_id,
                candidate_id=candidate_id,
                reason=reason,
            )
        )

    @staticmethod
    def _get(sample: Any, field: str) -> Any:
        if isinstance(sample, Mapping):
            return sample.get(field)
        return getattr(sample, field, None)

    @staticmethod
    def _valid_duplicate_group_value(value: Any) -> bool:
        return value is None or (
            isinstance(value, str) and bool(value.strip())
        )

    # =========================
    # Generation
    # =========================

    def generate(
        self,
        anchor: Any,
        candidates: Iterable[Any],
        *,
        duplicate_groups: Mapping[str, str | None] | None = None,
        seed: int | None = None,
        metadata_context: Iterable[Any] = (),
    ) -> NegativePairGenerationResult:
        result = NegativePairGenerationResult()
        raw_candidates = list(candidates)

        anchor_id = self._get(anchor, "sample_id")
        anchor_id = anchor_id if isinstance(anchor_id, str) else ""

        # Duplicate audit must be explicitly supplied.
        if not isinstance(duplicate_groups, Mapping):
            for candidate in raw_candidates:
                candidate_id = self._get(candidate, "sample_id")
                candidate_id = (
                    candidate_id if isinstance(candidate_id, str) else ""
                )

                result.candidates_seen += 1
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    "Duplicate-group audit is missing or invalid.",
                )

            return result

        try:
            normalized = normalize_negative_pair_metadata(
                [anchor, *raw_candidates],
                metadata_context=metadata_context,
            )
        except NegativePairMetadataError as exc:
            for candidate in raw_candidates:
                candidate_id = self._get(candidate, "sample_id")
                candidate_id = (
                    candidate_id if isinstance(candidate_id, str) else ""
                )

                result.candidates_seen += 1
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    f"Invalid canonical metadata: {exc}",
                )

            return result

        anchor_metadata = normalized[0]
        candidate_metadata = normalized[1:]
        anchor_id = anchor_metadata.sample_id
        anchor_problem = anchor_metadata.problem_id
        anchor_lineage = anchor_metadata.source_id
        anchor_split = anchor_metadata.split
        anchor_language = anchor_metadata.language

        if anchor_metadata.status != "success":
            for candidate in raw_candidates:
                candidate_id = self._get(candidate, "sample_id")
                candidate_id = (
                    candidate_id if isinstance(candidate_id, str) else ""
                )
                result.candidates_seen += 1
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    "Invalid anchor metadata: status is not success.",
                )
            return result

        # Anchor must have an explicit duplicate audit entry.
        if (
            anchor_id not in duplicate_groups
            or not self._valid_duplicate_group_value(
                duplicate_groups.get(anchor_id)
            )
        ):
            for candidate in raw_candidates:
                candidate_id = self._get(candidate, "sample_id")
                candidate_id = (
                    candidate_id if isinstance(candidate_id, str) else ""
                )

                result.candidates_seen += 1
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    "Anchor duplicate-group audit is incomplete or invalid.",
                )

            return result

        seen_pair_keys: set[tuple[str, str]] = set()

        for candidate, candidate_metadata_record in zip(
            raw_candidates,
            candidate_metadata,
        ):
            result.candidates_seen += 1

            candidate_id = candidate_metadata_record.sample_id

            if candidate_metadata_record.status != "success":
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    "Invalid candidate metadata: status is not success.",
                )
                continue

            candidate_problem = candidate_metadata_record.problem_id
            candidate_lineage = candidate_metadata_record.source_id
            candidate_split = candidate_metadata_record.split
            candidate_language = candidate_metadata_record.language

            # Candidate must have an explicit duplicate audit entry.
            if (
                candidate_id not in duplicate_groups
                or not self._valid_duplicate_group_value(
                    duplicate_groups.get(candidate_id)
                )
            ):
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    "Candidate duplicate-group audit is incomplete or invalid.",
                )
                continue

            # =========================
            # Eligibility checks
            # =========================

            if candidate_id == anchor_id:
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    "Self-pair is not allowed.",
                )
                continue

            if candidate_problem == anchor_problem:
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    "Same-problem negative candidate is excluded.",
                )
                continue

            if candidate_lineage == anchor_lineage:
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    "Shared source lineage is excluded.",
                )
                continue

            if candidate_split != anchor_split:
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    "Cross-split candidate is prohibited.",
                )
                continue

            if candidate_language != anchor_language:
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    "Cross-language candidate is prohibited.",
                )
                continue

            # Exact duplicate-group relationship.
            anchor_group = duplicate_groups[anchor_id]
            candidate_group = duplicate_groups[candidate_id]

            if (
                anchor_group is not None
                and candidate_group is not None
                and anchor_group == candidate_group
            ):
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    "Known exact-duplicate group relationship.",
                )
                continue

            # Deduplicate unordered candidate pairs.
            canonical_key = tuple(sorted((anchor_id, candidate_id)))

            if canonical_key in seen_pair_keys:
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    "Duplicate pair candidate.",
                )
                continue

            # =========================
            # Similarity screening
            # =========================

            try:
                passes_similarity = self.similarity_screener(
                    anchor,
                candidate,
                )
            except Exception as exc:
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    f"Similarity screening error: {type(exc).__name__}",
                )
                continue

            if passes_similarity is not True:
                self._reject(
                    result,
                    anchor_id,
                    candidate_id,
                    "Candidate rejected by similarity screening.",
                )
                continue

            # =========================
            # Pair creation
            # =========================

            seen_pair_keys.add(canonical_key)
            result.candidates_eligible += 1

            pair = PairRecord.create_canonical(
                pair_id=self.create_pair_id(*canonical_key),
                sample_a_id=anchor_id,
                sample_b_id=candidate_id,
                label=0,
                pair_type=PairType.NEGATIVE,
                split=PairSplit(anchor_split),
                source_a_id=anchor_lineage,
                source_b_id=candidate_lineage,
                problem_a_id=anchor_problem,
                problem_b_id=candidate_problem,
                generation_method="cross_problem_sampling",
                created_seed=seed,
                language=anchor_language,
            )

            result.pairs.append(pair)

        return result