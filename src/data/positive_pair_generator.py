from __future__ import annotations
import hashlib
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Iterable
from src.data.canonical_metadata import (
    CanonicalMetadataError,
    CanonicalSampleMetadata,
    normalize_language,
)
from src.data.pair_models import (
    PairRecord,
    PairSplit,
    PairType,
)

@dataclass(frozen=True)
class PositivePairRejection:
    variant_id: str
    reason: str
    code: str = "INVALID_METADATA"


@dataclass
class PositivePairGenerationResult:
    pairs: list[PairRecord] = field(default_factory=list)
    variants_seen: int = 0
    variants_eligible: int = 0
    variants_rejected: int = 0
    rejections: list[PositivePairRejection] = field(default_factory=list)

    @property
    def pairs_generated(self) -> int:
        return len(self.pairs)


class PositivePairGenerator:
    """Generate synthetic positive pairs from originals and validated variants."""

    def __init__(self) -> None:
        pass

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
        result: PositivePairGenerationResult,
        variant_id: str,
        reason: str,
        code: str = "INVALID_METADATA",
    ) -> None:
        result.variants_rejected += 1
        result.rejections.append(
            PositivePairRejection(
                variant_id=variant_id,
                reason=reason,
                code=code,
            )
        )

    @staticmethod
    def _language(value: Any) -> tuple[str | None, str | None, str | None]:
        if value is None or (
            isinstance(value, str) and not value.strip()
        ):
            return None, "MISSING_LANGUAGE", "Language metadata is missing."
        if not isinstance(value, str):
            return None, "INVALID_LANGUAGE", "Language metadata is invalid."
        try:
            return normalize_language(value), None, None
        except CanonicalMetadataError as exc:
            return (
                None,
                "UNSUPPORTED_LANGUAGE",
                str(exc),
            )

    @staticmethod
    def _canonical_variant(
        variant_id: str,
        value: Any,
    ) -> CanonicalSampleMetadata | None:
        if value is None:
            return None
        if isinstance(value, CanonicalSampleMetadata):
            row = value.to_row()
        elif isinstance(value, Mapping):
            row = value
        else:
            raise CanonicalMetadataError(
                "Canonical variant metadata must be a mapping or "
                "CanonicalSampleMetadata."
            )
        record = CanonicalSampleMetadata.from_mapping(row)
        if record.sample_id != variant_id:
            raise CanonicalMetadataError(
                "Canonical variant sample_id does not match variant_id."
            )
        return record

    def generate(
        self,
        original_samples: Iterable[Any],
        variant_records: Iterable[Any],
        *,
        canonical_variant_metadata: (
            Mapping[str, CanonicalSampleMetadata | Mapping[str, Any]]
            | None
        ) = None,
    ) -> PositivePairGenerationResult:
        result = PositivePairGenerationResult()

        originals_by_id = {
            sample.sample_id: sample
            for sample in original_samples
        }

        seen_pair_keys: set[tuple[str, str]] = set()

        for variant in variant_records:
            result.variants_seen += 1

            variant_id = variant.variant_id
            original_sample_id = variant.original_sample_id

            # Registry should contain validated variants.
            validation_status = str(
                variant.validation_status
            ).strip().upper()

            if validation_status != "PASS":
                self._reject(
                    result,
                    variant_id,
                    f"Variant validation status is {validation_status!r}, not PASS.",
                )
                continue

            original = originals_by_id.get(original_sample_id)

            if original is None:
                self._reject(
                    result,
                    variant_id,
                    "Original sample is missing from the loaded source set.",
                )
                continue

            source_id = getattr(original, "source_id", None)
            if not isinstance(source_id, str) or not source_id.strip():
                self._reject(
                    result,
                    variant_id,
                    "Original sample is missing its source_id lineage.",
                )
                continue

            if source_id == original_sample_id:
                self._reject(
                    result,
                    variant_id,
                    "source_id must be distinct from original_sample_id.",
                )
                continue

            if variant_id == original_sample_id:
                self._reject(
                    result,
                    variant_id,
                    "Variant ID must differ from original sample ID.",
                )
                continue

            if str(variant.problem_id) != str(original.problem_id):
                self._reject(
                    result,
                    variant_id,
                    "Variant problem ID does not match original sample.",
                )
                continue

            if str(variant.split) != str(original.split):
                self._reject(
                    result,
                    variant_id,
                    "Variant split does not match original sample split.",
                )
                continue

            original_language, language_error, language_message = (
                self._language(getattr(original, "language", None))
            )
            if language_error is not None:
                self._reject(
                    result,
                    variant_id,
                    f"Original {language_message}",
                    f"ORIGINAL_{language_error}",
                )
                continue

            canonical_variant = None
            if canonical_variant_metadata is not None:
                try:
                    canonical_variant = self._canonical_variant(
                        variant_id,
                        canonical_variant_metadata.get(variant_id),
                    )
                except CanonicalMetadataError as exc:
                    self._reject(
                        result,
                        variant_id,
                        f"Invalid canonical variant metadata: {exc}",
                        "INVALID_CANONICAL_VARIANT_METADATA",
                    )
                    continue
                if canonical_variant is None:
                    self._reject(
                        result,
                        variant_id,
                        "Canonical variant metadata is missing.",
                        "MISSING_CANONICAL_VARIANT_METADATA",
                    )
                    continue
                if (
                    canonical_variant.original_sample_id
                    != original_sample_id
                    or canonical_variant.source_id != source_id
                    or canonical_variant.problem_id != str(original.problem_id)
                    or canonical_variant.split != str(original.split)
                    or canonical_variant.status != "success"
                ):
                    self._reject(
                        result,
                        variant_id,
                        "Canonical variant metadata conflicts with its original or registry record.",
                        "CONFLICTING_CANONICAL_VARIANT_METADATA",
                    )
                    continue

            variant_language_value = getattr(variant, "language", None)
            if (
                variant_language_value is None
                and canonical_variant is not None
            ):
                variant_language_value = canonical_variant.language

            variant_language, language_error, language_message = (
                self._language(variant_language_value)
            )
            if language_error is not None:
                self._reject(
                    result,
                    variant_id,
                    f"Variant {language_message.lower()}",
                    f"VARIANT_{language_error}",
                )
                continue

            if (
                canonical_variant is not None
                and getattr(variant, "language", None) is not None
            ):
                registry_language, registry_error, registry_message = (
                    self._language(getattr(variant, "language"))
                )
                if registry_error is not None:
                    self._reject(
                        result,
                        variant_id,
                        f"Variant {registry_message}",
                        f"VARIANT_{registry_error}",
                    )
                    continue
                if registry_language != canonical_variant.language:
                    self._reject(
                        result,
                        variant_id,
                        "Variant language conflicts with canonical metadata.",
                        "CONFLICTING_VARIANT_LANGUAGE",
                    )
                    continue

            if original_language != variant_language:
                self._reject(
                    result,
                    variant_id,
                    "Variant language does not match original sample language.",
                    "LANGUAGE_MISMATCH",
                )
                continue

            canonical_key = tuple(
                sorted((original_sample_id, variant_id))
            )

            if canonical_key in seen_pair_keys:
                self._reject(
                    result,
                    variant_id,
                    "Duplicate positive pair detected.",
                )
                continue

            seen_pair_keys.add(canonical_key)
            result.variants_eligible += 1

            pair_id = self.create_pair_id(*canonical_key)

            pair = PairRecord.create_canonical(
                pair_id=pair_id,
                sample_a_id=original_sample_id,
                sample_b_id=variant_id,
                label=1,
                pair_type=PairType.POSITIVE,
                split=PairSplit(str(original.split)),
                source_a_id=source_id,
                source_b_id=source_id,
                problem_a_id=str(original.problem_id),
                problem_b_id=str(original.problem_id),
                generation_method=f"transformation:{variant.transformation_type}",
                created_seed=variant.generation_seed,
                language=original_language,
            )

            result.pairs.append(pair)

        return result
