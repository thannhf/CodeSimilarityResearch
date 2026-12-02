
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable


@dataclass(frozen=True)
class SampleRunError:
    sample_id: str
    error_type: str
    message: str
    persistence_failures: tuple[Any, ...] = ()


@dataclass(frozen=True)
class BatchPersistenceFailure:
    sample_id: str
    persistence_result: Any


@dataclass
class VariantGenerationBatchResult:
    master_seed: int
    samples_processed: int = 0
    samples_succeeded: int = 0
    samples_failed: int = 0
    variants_written: int = 0
    variants_registered: int = 0
    sample_results: list[Any] = field(default_factory=list)
    errors: list[SampleRunError] = field(default_factory=list)
    samples_partial: int = 0

    @property
    def success_rate(self) -> float:
        outcome_count = (
            self.samples_succeeded
            + self.samples_partial
            + self.samples_failed
        )
        if outcome_count == 0:
            return 0.0

        return self.samples_succeeded / outcome_count

    @property
    def persistence_failures(self) -> tuple[BatchPersistenceFailure, ...]:
        return tuple(
            BatchPersistenceFailure(
                sample_id=error.sample_id,
                persistence_result=failure,
            )
            for error in self.errors
            for failure in error.persistence_failures
        )

    @property
    def status(self) -> str:
        if self.samples_failed == 0 and self.samples_partial == 0:
            return "SUCCESS"

        if self.samples_succeeded == 0 and self.samples_partial == 0:
            return "FAILED"

        return "PARTIAL"


class VariantGenerationRunner:
    """Run variant generation over a collection of loaded samples."""

    def __init__(
        self,
        orchestrator: Any,
        master_seed: int = 42,
    ) -> None:
        if not isinstance(master_seed, int):
            raise ValueError("master_seed must be an integer.")

        self.orchestrator = orchestrator
        self.master_seed = master_seed

    def derive_sample_seed(self, sample_id: str) -> int:
        """Derive a stable deterministic seed for a sample."""

        payload = f"{self.master_seed}:{sample_id}".encode("utf-8")
        digest = hashlib.sha256(payload).digest()

        # Use the first 4 bytes as an unsigned 32-bit seed.
        return int.from_bytes(digest[:4], byteorder="big")

    def run(
        self,
        samples: Iterable[Any],
    ) -> VariantGenerationBatchResult:
        """Process samples sequentially and isolate per-sample errors."""

        batch_result = VariantGenerationBatchResult(
            master_seed=self.master_seed,
        )

        for sample in samples:
            batch_result.samples_processed += 1

            try:
                seed = self.derive_sample_seed(sample.sample_id)

                result = self.orchestrator.process_sample(
                    sample_id=sample.sample_id,
                    problem_id=sample.problem_id,
                    split=sample.split,
                    original_source=sample.source_text,
                    original_source_path=sample.source_path,
                    seed=seed,
                )

                failed_count = result.failed_count
                written_count = result.written_count
                registered_count = result.registered_count
                persistence_results = getattr(
                    result,
                    "persistence_results",
                    None,
                )
                if persistence_results is not None:
                    persistence_results = tuple(persistence_results)
                    failed_results = tuple(
                        item
                        for item in persistence_results
                        if not item.success
                    )
                    failed_count = max(failed_count, len(failed_results))
                    successful_count = sum(
                        bool(item.success) for item in persistence_results
                    )
                else:
                    failed_results = ()
                    successful_count = registered_count

                batch_result.sample_results.append(result)
                batch_result.variants_written += written_count
                batch_result.variants_registered += registered_count

                if failed_count == 0:
                    batch_result.samples_succeeded += 1
                    continue

                error_details = [
                    getattr(item, "error_details", None)
                    for item in failed_results
                ]
                error_types = {
                    details.error_type
                    for details in error_details
                    if details is not None
                }
                error_type = (
                    next(iter(error_types))
                    if len(error_types) == 1
                    else "VariantPersistenceError"
                )
                messages = []
                for item, details in zip(failed_results, error_details):
                    message = (
                        getattr(details, "message", None)
                        if details is not None
                        else None
                    ) or getattr(item, "error", None)
                    if message:
                        messages.append(
                            f"{getattr(item, 'variant_id', 'unknown')}: "
                            f"{message}"
                        )
                if not messages:
                    messages.append(
                        f"{failed_count} variant persistence operation(s) "
                        "failed."
                    )

                if successful_count > 0:
                    batch_result.samples_partial += 1
                else:
                    batch_result.samples_failed += 1

                batch_result.errors.append(
                    SampleRunError(
                        sample_id=sample.sample_id,
                        error_type=error_type,
                        message="; ".join(messages),
                        persistence_failures=failed_results,
                    )
                )

            except Exception as exc:
                batch_result.samples_failed += 1
                batch_result.errors.append(
                    SampleRunError(
                        sample_id=sample.sample_id,
                        error_type=type(exc).__name__,
                        message=str(exc),
                    )
                )

        return batch_result
