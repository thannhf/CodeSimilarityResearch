from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from dataclasses import dataclass, fields
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Iterable, Mapping

from scripts.generate_source_splits import run_source_split
from src.data.canonical_metadata import (
    CanonicalSampleMetadata,
    normalize_language,
)
from src.data.final_dataset_contract import (
    FINAL_DATASET_CONTRACT_VERSION,
    dataset_payload_fingerprint,
    serialize_pairs,
)
from src.data.final_dataset_exporter import FinalDatasetExporter
from src.data.final_dataset_validation_config import (
    FinalDatasetValidationConfig,
)
from src.data.final_dataset_validation_models import (
    FinalDatasetValidationIssue,
    FinalDatasetValidationReport,
    FinalDatasetValidationStatus,
)
from src.data.final_dataset_validator import FinalDatasetValidator
from src.data.negative_pair_generator import NegativePairGenerator
from src.data.negative_pair_similarity_screener import TokenJaccardScreener
from src.data.pair_assembler import PairAssembler
from src.data.pair_candidate_partitioner import PairCandidatePartitioner
from src.data.pair_final_selector import PairFinalSelector
from src.data.pair_label_quota_planner import PairLabelQuotaPlanner
from src.data.pair_models import PairRecord, PairSplit, PairType
from src.data.pair_selection_models import (
    PairSelectionConfig,
    PairSelectionResult,
    PairSelectionStatus,
)
from src.data.pair_selection_result_assembler import (
    PairSelectionResultAssembler,
)
from src.data.pipeline_artifacts import (
    VALIDATION_REPORT_SCHEMA_VERSION,
    PipelineArtifact,
    PipelineArtifactStore,
    PipelineStageCheckpoint,
    PIPELINE_REPORT_SCHEMA_VERSION,
    RELEASE_MANIFEST_SCHEMA_VERSION,
)
from src.data.pipeline_stage_io import (
    loaded_sample_index,
    persist_verified_json,
    read_json_object,
)
from src.data.positive_pair_generator import PositivePairGenerator
from src.data.unified_pipeline_config import UnifiedPipelineConfig
from src.data.variant_generation_bootstrap import (
    build_default_loader,
    build_default_runner,
)
from src.data.variant_generation_run_summary import (
    VariantGenerationRunSummaryBuilder,
    VariantGenerationRunSummaryExporter,
)
from src.data.variant_registry import VariantRegistry
from src.data.variant_registry_metadata_adapter import (
    adapt_variant_registry_records,
)
from src.data.variant_generation_cli import prepare_samples_for_pipeline
from src.safety.safe_persistence import CollisionMode
from src.safety.safe_persistence import (
    CommitState,
    PersistenceStatus,
    VerificationState,
)


_STAGE_ORDER = (
    "source_split",
    "sample_loading",
    "variant_generation",
    "pair_generation",
    "pair_assembly",
    "selection",
    "validation",
    "export",
    "manifest",
)


@dataclass(frozen=True)
class PipelineStageResult:
    stage: str
    status: str
    started_at: str
    finished_at: str
    duration_ms: int
    counts: Mapping[str, int]
    inputs: tuple[Mapping[str, str], ...]
    outputs: tuple[Mapping[str, str], ...]
    error: Mapping[str, str] | None = None
    resumed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "stage": self.stage,
            "status": self.status,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_ms": self.duration_ms,
            "counts": dict(self.counts),
            "inputs": [dict(item) for item in self.inputs],
            "outputs": [dict(item) for item in self.outputs],
            "error": dict(self.error) if self.error is not None else None,
            "resumed": self.resumed,
        }


@dataclass(frozen=True)
class PipelineRunResult:
    status: str
    run_id: str
    config_fingerprint: str
    stages: tuple[PipelineStageResult, ...]
    errors: tuple[Mapping[str, str], ...]
    report_path: Path
    release_state: str = "FAILED"


class E2EPipelineOrchestrator:
    """Run the verified production data pipeline in declared stage order."""

    def __init__(
        self,
        config: UnifiedPipelineConfig,
        *,
        source_split_runner: Callable[[UnifiedPipelineConfig], Any] = (
            run_source_split
        ),
        loader_factory: Callable[..., Any] = build_default_loader,
        variant_runner_factory: Callable[..., Any] = build_default_runner,
    ) -> None:
        self.config = config
        self.store = PipelineArtifactStore(config)
        self.source_split_runner = source_split_runner
        self.loader_factory = loader_factory
        self.variant_runner_factory = variant_runner_factory
        self.stages: list[PipelineStageResult] = []
        self.errors: list[Mapping[str, str]] = []
        self._canonical_metadata: list[CanonicalSampleMetadata] = []
        self._original_samples: list[Any] = []
        self._selection_result: Any = None
        self._selected_pairs: tuple[PairRecord, ...] = ()
        self._validation_report: FinalDatasetValidationReport | None = None
        self._manifest_inputs: Mapping[str, PipelineArtifact] | None = None
        self._recovery_reports = ()
        self._recovery_failed = False
        self._export_verified = False
        self._run_id = datetime.now(timezone.utc).strftime(
            "%Y%m%dT%H%M%S%fZ"
        )

    def run(self) -> PipelineRunResult:
        self.config.validate_runtime_inputs(require_split_file=False)
        try:
            self._recovery_reports = (
                self.store.recover_persistence_transactions()
            )
            unresolved = [
                str(path)
                for report in self._recovery_reports
                for path in report.unresolved
            ]
            failed_reports = [
                report for report in self._recovery_reports
                if not report.succeeded
            ]
            if unresolved or failed_reports:
                self._recovery_failed = True
                recovery_errors = [
                    report.error
                    for report in failed_reports
                    if report.error
                ]
                details = []
                if unresolved:
                    details.append(
                        "unresolved paths: " + ", ".join(sorted(unresolved))
                    )
                if recovery_errors:
                    details.append("; ".join(recovery_errors))
                raise RuntimeError(
                    "Persistence startup recovery is unresolved; "
                    "pipeline writers are blocked."
                    + (f" {' '.join(details)}" if details else "")
                )
        except Exception as exc:
            self._recovery_failed = True
            self.errors.append(
                {
                    "error_type": type(exc).__name__,
                    "message": str(exc),
                    "stage": "recovery",
                    "cause_type": (
                        type(exc.__cause__).__name__
                        if exc.__cause__ is not None
                        else ""
                    ),
                    "cause_message": (
                        str(exc.__cause__)
                        if exc.__cause__ is not None
                        else ""
                    ),
                }
            )
            return self._finish(persist_report=False)

        actions = (
            ("source_split", self._source_split),
            ("sample_loading", self._sample_loading),
            ("variant_generation", self._variant_generation),
            ("pair_generation", self._pair_generation),
            ("pair_assembly", self._pair_assembly),
            ("selection", self._selection),
            ("validation", self._validation),
            ("export", self._export),
            ("manifest", self._manifest),
        )
        for stage, action in actions:
            try:
                checkpoint = self.store.stage_checkpoint(stage)
                if checkpoint is None:
                    self._execute(stage, action)
                else:
                    self._restore_checkpoint(checkpoint)
            except Exception as exc:
                self._execute(
                    stage,
                    lambda error=exc: self._raise_checkpoint_error(error),
                )
            if self._has_failed_stage():
                break
            if stage == "validation" and self.stages[-1].status != "SUCCESS":
                break
        return self._finish()

    @staticmethod
    def _raise_checkpoint_error(error: Exception) -> Mapping[str, Any]:
        raise error

    def _execute(self, stage: str, action: Callable[[], Mapping[str, Any]]) -> None:
        started = datetime.now(timezone.utc)
        clock = time.perf_counter()
        try:
            details = action()
            status = str(details.get("status", "SUCCESS"))
            if status not in {"SUCCESS", "PARTIAL", "FAILED"}:
                raise RuntimeError(
                    f"{stage} returned unsupported stage status {status!r}."
                )
            error = details.get("error")
        except Exception as exc:
            status = "FAILED"
            error = {
                "error_type": type(exc).__name__,
                "message": str(exc),
                "stage": stage,
                "cause_type": (
                    type(exc.__cause__).__name__
                    if exc.__cause__ is not None
                    else ""
                ),
                "cause_message": (
                    str(exc.__cause__) if exc.__cause__ is not None else ""
                ),
            }
            self.errors.append(error)
            details = {"counts": {}, "inputs": (), "outputs": ()}

        finished = datetime.now(timezone.utc)
        self.stages.append(
            PipelineStageResult(
                stage=stage,
                status=status,
                started_at=started.isoformat(),
                finished_at=finished.isoformat(),
                duration_ms=max(
                    0,
                    int((time.perf_counter() - clock) * 1000),
                ),
                counts=details.get("counts", {}),
                inputs=tuple(details.get("inputs", ())),
                outputs=tuple(details.get("outputs", ())),
                error=error,
            )
        )
        if stage == "manifest" and status in {"SUCCESS", "PARTIAL"}:
            try:
                self._finalize_manifest_report()
            except Exception as exc:
                self.errors.append(
                    {
                        "error_type": type(exc).__name__,
                        "message": str(exc),
                        "stage": "manifest",
                    }
                )
                previous = self.stages[-1]
                self.stages[-1] = PipelineStageResult(
                    stage=previous.stage,
                    status="FAILED",
                    started_at=previous.started_at,
                    finished_at=datetime.now(timezone.utc).isoformat(),
                    duration_ms=previous.duration_ms,
                    counts=previous.counts,
                    inputs=previous.inputs,
                    outputs=previous.outputs,
                    error={
                        "error_type": type(exc).__name__,
                        "message": str(exc),
                        "stage": "manifest",
                    },
                )
        if status in {"PARTIAL", "FAILED"}:
            self.errors.extend(details.get("errors", ()))

    def _restore_checkpoint(
        self,
        checkpoint: PipelineStageCheckpoint,
    ) -> None:
        started = datetime.now(timezone.utc).isoformat()
        inputs = {artifact.name: artifact for artifact in checkpoint.inputs}
        outputs = {artifact.name: artifact for artifact in checkpoint.outputs}
        stage_result = PipelineStageResult(
            stage=checkpoint.stage,
            status=checkpoint.outcome,
            started_at=started,
            finished_at=started,
            duration_ms=0,
            counts=dict(checkpoint.counts),
            inputs=self._artifact_refs(checkpoint.inputs),
            outputs=self._artifact_refs(checkpoint.outputs),
            resumed=True,
        )
        if checkpoint.stage == "sample_loading":
            self._restore_loaded_samples(outputs["sample_index"])
        elif checkpoint.stage == "selection":
            selected = self._pairs_from_payload(
                read_json_object(Path(outputs["selected_pairs"].path))
            )
            selection_report = read_json_object(
                Path(outputs["selection_report"].path)
            )
            if selection_report.get("total_selected_count") != len(selected):
                raise ValueError(
                    "Selection checkpoint count does not match selected "
                    "pairs."
                )
            self._selected_pairs = selected
            self._selection_result = PairSelectionResult(
                selected_pairs=selected,
                positive_count=sum(pair.label == 1 for pair in selected),
                negative_count=sum(pair.label == 0 for pair in selected),
                total_count=len(selected),
                selection_status=PairSelectionStatus(
                    selection_report["status"]
                ),
            )
        elif checkpoint.stage == "validation":
            validation_payload = read_json_object(
                Path(outputs["validation_report"].path)
            )
            self._validation_report = self._validation_report_from_payload(
                validation_payload
            )
            if (
                self._validation_report.dataset_fingerprint
                != dataset_payload_fingerprint(self._selected_pairs)
                or self._validation_report.config_fingerprint
                != self.config.fingerprint
                or self._validation_report.contract_version
                != FINAL_DATASET_CONTRACT_VERSION
                or self._validation_report.total_pairs
                != len(self._selected_pairs)
                or self._validation_report.positive_count
                != sum(
                    pair.label == 1 for pair in self._selected_pairs
                )
                or self._validation_report.negative_count
                != sum(
                    pair.label == 0 for pair in self._selected_pairs
                )
            ):
                raise ValueError(
                    "Validation checkpoint is not bound to the selected "
                    "dataset and active configuration."
                )
        elif checkpoint.stage == "export":
            if self._validation_report is None:
                raise ValueError(
                    "Export checkpoint cannot be restored without validation."
                )
            if (
                self._validation_report.status
                is not FinalDatasetValidationStatus.PASS
                or self._validation_report.config_fingerprint
                != self.config.fingerprint
                or self._validation_report.contract_version
                != FINAL_DATASET_CONTRACT_VERSION
            ):
                raise ValueError(
                    "Export checkpoint does not have a passing, compatible "
                    "validation report."
                )
            exported = Path(outputs["final_dataset"].path).read_bytes()
            expected = serialize_pairs(self._selected_pairs)
            if (
                exported != expected
                or hashlib.sha256(exported).hexdigest()
                != self._validation_report.dataset_fingerprint
            ):
                raise ValueError(
                    "Export checkpoint does not match the validated payload."
                )
            self._export_verified = True
        elif checkpoint.stage == "manifest":
            self._manifest_inputs = inputs
            release = read_json_object(
                Path(outputs["release_manifest"].path)
            )
            final_dataset = inputs["final_dataset"]
            validation_report = inputs["validation_report"]
            expected_release = self._release_manifest_payload(
                final_dataset,
                validation_report,
            )
            if release != expected_release:
                mismatched_fields = sorted(
                    key
                    for key in set(release) | set(expected_release)
                    if release.get(key) != expected_release.get(key)
                )
                raise ValueError(
                    "Release manifest does not match verified pipeline "
                    f"checkpoints: {', '.join(mismatched_fields)}."
                )
            report = read_json_object(Path(outputs["pipeline_report"].path))
            if (
                report.get("schema_version") != PIPELINE_REPORT_SCHEMA_VERSION
                or report.get("config_fingerprint") != self.config.fingerprint
                or report.get("release_state") != release["status"]
                or report.get("status") != self._overall_status()
            ):
                raise ValueError(
                    "Pipeline report checkpoint does not match the release "
                    "manifest."
                )
            if isinstance(report.get("run_id"), str):
                self._run_id = report["run_id"]

        self.stages.append(stage_result)
        self.errors.extend(checkpoint.errors)

    def _restore_loaded_samples(self, sample_index_artifact: PipelineArtifact) -> None:
        loader = self.loader_factory(
            metadata_path=self.config.metadata_path,
            splits_path=self.config.splits_path,
            source_root=self.config.source_root,
            language=self.config.language,
        )
        samples = [
            sample
            for sample in loader.load()
            if normalize_language(sample.language) == self.config.language
        ]
        sample_payload = read_json_object(Path(sample_index_artifact.path))
        if loaded_sample_index(
            samples,
            source_root=self.config.source_root,
        ) != sample_payload:
            raise ValueError(
                "Loaded source samples do not match the validated sample "
                "checkpoint."
            )
        self._original_samples = samples
        self._canonical_metadata = [
            CanonicalSampleMetadata.from_mapping(record)
            for record in sample_payload["samples"]
        ]

    @staticmethod
    def _validation_report_from_payload(
        payload: Mapping[str, Any],
    ) -> FinalDatasetValidationReport:
        if payload.get("schema_version") != VALIDATION_REPORT_SCHEMA_VERSION:
            raise ValueError("Validation report checkpoint schema mismatch.")
        issues = tuple(
            FinalDatasetValidationIssue(
                code=item["code"],
                message=item["message"],
                severity=FinalDatasetValidationStatus(item["severity"]),
                pair_id=item.get("pair_id"),
                field=item.get("field"),
                details=tuple(
                    sorted(
                        (str(key), str(value))
                        for key, value in item.get("details", {}).items()
                    )
                ),
            )
            for item in payload["issues"]
        )
        return FinalDatasetValidationReport(
            status=FinalDatasetValidationStatus(payload["status"]),
            total_pairs=payload["total_pairs"],
            positive_count=payload["positive_count"],
            negative_count=payload["negative_count"],
            issues=issues,
            dataset_fingerprint=payload["dataset_fingerprint"],
            contract_version=payload["contract_version"],
            config_fingerprint=payload["config_fingerprint"],
        )

    def _has_failed_stage(self) -> bool:
        return bool(self.stages and self.stages[-1].status == "FAILED")

    def _source_split(self) -> Mapping[str, Any]:
        artifacts = self.source_split_runner(self.config)
        checkpoint = self.store.stage_checkpoint("source_split")
        if checkpoint is None:
            raise RuntimeError(
                "Source split stage did not publish its checkpoint."
            )
        inputs = (
            self.store.verify_stage_inputs("sample_loading")[
                "source_metadata"
            ],
        )
        return {
            "counts": dict(checkpoint.counts),
            "inputs": self._artifact_refs(inputs),
            "outputs": self._artifact_refs(artifacts.values()),
        }

    def _sample_loading(self) -> Mapping[str, Any]:
        self.config.validate_runtime_inputs()
        samples, variant_inputs = prepare_samples_for_pipeline(
            self.config,
            self.loader_factory,
        )
        inputs = self.store.verify_stage_inputs("sample_loading")
        self._original_samples = samples
        sample_payload = read_json_object(
            self.store.expected_output_paths("sample_loading")[
                "sample_index"
            ]
        )
        self._canonical_metadata = [
            CanonicalSampleMetadata.from_mapping(record)
            for record in sample_payload["samples"]
        ]
        return {
            "counts": {"samples_loaded": len(samples)},
            "inputs": self._artifact_refs(inputs.values()),
            "outputs": self._artifact_refs(variant_inputs.values()),
        }

    def _variant_generation(self) -> Mapping[str, Any]:
        inputs = self.store.verify_stage_inputs("variant_generation")
        selected = [
            sample
            for sample in self._original_samples
            if sample.split in set(self.config.selected_splits)
        ]
        started = datetime.now(timezone.utc)
        batch_result = self.variant_runner_factory(
            pipeline_config=self.config
        ).run(selected)
        finished = datetime.now(timezone.utc)
        summary = VariantGenerationRunSummaryBuilder.build(
            batch_result,
            dataset=self.config.dataset_name,
            split=self.config.split_label,
            started_at=started.isoformat(),
            finished_at=finished.isoformat(),
        )
        VariantGenerationRunSummaryExporter.export_json(
            summary,
            self.config.report_path,
        )
        if summary.variants_written != summary.variants_registered:
            raise RuntimeError(
                "Variant stage has written artifacts that are not all "
                "registered; downstream pair generation is blocked."
            )
        if summary.status == "FAILED":
            raise RuntimeError(
                "Variant generation failed; downstream stages are blocked."
            )
        errors = tuple(
            {
                "error_type": str(item.get("error_type", "VariantError")),
                "message": str(item.get("message", "")),
                "stage": "variant_generation",
            }
            for item in summary.errors
        )
        counts = {
            "samples_processed": summary.samples_processed,
            "samples_succeeded": summary.samples_succeeded,
            "samples_partial": summary.samples_partial,
            "samples_failed": summary.samples_failed,
            "variants_written": summary.variants_written,
            "variants_registered": summary.variants_registered,
        }
        variant_outputs = self.store.publish_stage(
            stage="variant_generation",
            inputs=inputs,
            outputs=self.store.expected_output_paths("variant_generation"),
            outcome="PARTIAL" if summary.status == "PARTIAL" else "SUCCESS",
            counts=counts,
            errors=errors,
        )
        return {
            "status": "PARTIAL" if summary.status == "PARTIAL" else "SUCCESS",
            "counts": counts,
            "inputs": self._artifact_refs(inputs.values()),
            "outputs": self._artifact_refs(variant_outputs.values()),
            "errors": errors,
        }

    def _pair_generation(self) -> Mapping[str, Any]:
        inputs = self.store.verify_stage_inputs("pair_generation")
        originals_by_id = {
            record.sample_id: record
            for record in self._canonical_metadata
        }
        registry_rows = VariantRegistry(self.config.registry_path).read_all()
        canonical_variants = adapt_variant_registry_records(
            registry_rows,
            originals_by_id=originals_by_id,
            source_root=self.config.source_root,
        )
        variants_by_id = {
            record.sample_id: record for record in canonical_variants
        }
        registry_records = []
        for row in registry_rows:
            record = dict(row)
            record["variant_index"] = int(record["variant_index"])
            record["generation_seed"] = int(record["generation_seed"])
            record["language"] = variants_by_id[row["variant_id"]].language
            registry_records.append(SimpleNamespace(**record))
        original_samples = [
            sample
            for sample in self._original_samples
            if sample.split in set(self.config.selected_splits)
        ]
        canonical_by_id = {
            record.sample_id: record
            for record in self._canonical_metadata
        }
        negative_samples = {
            sample.sample_id: SimpleNamespace(
                **canonical_by_id[sample.sample_id].to_row(),
                source_text=sample.source_text,
            )
            for sample in original_samples
        }
        positive_result = PositivePairGenerator().generate(
            original_samples,
            registry_records,
            canonical_variant_metadata=variants_by_id,
        )

        duplicate_groups = self._read_duplicate_groups()
        screener = TokenJaccardScreener(
            threshold=float(
                self.config.raw["negative_screening"]["threshold"]
            )
        )
        negative_generator = NegativePairGenerator(screener)
        negative_results = []
        negative_target = self.config.raw["negative_pairs"][
            "target_per_anchor"
        ]
        for anchor in original_samples:
            candidates = [
                negative_samples[candidate.sample_id]
                for candidate in original_samples
                if candidate.sample_id != anchor.sample_id
            ]
            result = negative_generator.generate(
                negative_samples[anchor.sample_id],
                candidates,
                duplicate_groups=duplicate_groups,
                seed=self.config.random_seed,
                metadata_context=(
                    *self._canonical_metadata,
                    *canonical_variants,
                ),
            )
            result.pairs = result.pairs[:negative_target]
            negative_results.append(result)

        pairs = list(positive_result.pairs)
        for result in negative_results:
            pairs.extend(result.pairs)
        pair_payload = {
            "schema_version": "pair-candidates/1.0.0",
            "pairs": [self._pair_to_dict(pair) for pair in pairs],
        }
        paths = self.store.expected_output_paths("pair_generation")
        persist_verified_json(paths["pair_candidates"], pair_payload)
        persist_verified_json(
            paths["pair_generation_report"],
            {
                "schema_version": "pair-generation-report/1.0.0",
                "status": "SUCCESS",
                "positive_pairs": len(positive_result.pairs),
                "negative_pairs": sum(
                    len(result.pairs) for result in negative_results
                ),
                "positive_rejections": [
                    {
                        "variant_id": rejection.variant_id,
                        "code": rejection.code,
                        "reason": rejection.reason,
                    }
                    for rejection in positive_result.rejections
                ],
                "negative_rejections": sum(
                    len(result.rejections) for result in negative_results
                ),
                "negative_rejection_details": [
                    {
                        "anchor_id": rejection.anchor_id,
                        "candidate_id": rejection.candidate_id,
                        "reason": rejection.reason,
                    }
                    for result in negative_results
                    for rejection in result.rejections
                ],
            },
        )
        outputs = self.store.publish_stage(
            stage="pair_generation",
            inputs=inputs,
            outputs=paths,
            counts={
                "positive_pairs": len(positive_result.pairs),
                "negative_pairs": sum(
                    len(result.pairs) for result in negative_results
                ),
            },
        )
        counts = {
            "positive_pairs": len(positive_result.pairs),
            "negative_pairs": sum(
                len(result.pairs) for result in negative_results
            ),
        }
        return {
            "counts": counts,
            "inputs": self._artifact_refs(inputs.values()),
            "outputs": self._artifact_refs(outputs.values()),
        }

    def _pair_assembly(self) -> Mapping[str, Any]:
        inputs = self.store.verify_stage_inputs("pair_assembly")
        payload = read_json_object(Path(inputs["pair_candidates"].path))
        pairs = self._pairs_from_payload(payload)
        result = PairAssembler().assemble(
            (pair for pair in pairs if pair.pair_type is PairType.POSITIVE),
            (pair for pair in pairs if pair.pair_type is PairType.NEGATIVE),
        )
        paths = self.store.expected_output_paths("pair_assembly")
        persist_verified_json(
            paths["assembled_pairs"],
            {
                "schema_version": "assembled-pairs/1.0.0",
                "pairs": [
                    self._pair_to_dict(pair) for pair in result.pairs
                ],
            },
        )
        persist_verified_json(
            paths["assembly_report"],
            {
                "schema_version": "pair-assembly-report/1.0.0",
                "status": result.assembly_status,
                "total_count": result.total_count,
                "positive_count": result.positive_count,
                "negative_count": result.negative_count,
                "duplicate_pair_count": result.duplicate_pair_count,
            },
        )
        outputs = self.store.publish_stage(
            stage="pair_assembly",
            inputs=inputs,
            outputs=paths,
            counts={
                "pairs_assembled": result.total_count,
                "duplicates_removed": result.duplicate_pair_count,
            },
        )
        return {
            "counts": {
                "pairs_assembled": result.total_count,
                "duplicates_removed": result.duplicate_pair_count,
            },
            "inputs": self._artifact_refs(inputs.values()),
            "outputs": self._artifact_refs(outputs.values()),
        }

    def _selection(self) -> Mapping[str, Any]:
        inputs = self.store.verify_stage_inputs("selection")
        pairs = self._pairs_from_payload(
            read_json_object(Path(inputs["assembled_pairs"].path))
        )
        partition = PairCandidatePartitioner().partition(pairs)
        selection_config = PairSelectionConfig(
            seed=self.config.random_seed,
            balance_labels=self.config.pair_quota.balance_labels_per_split,
            prefer_endpoint_diversity=bool(
                self.config.raw["pair_selection"][
                    "prefer_endpoint_diversity"
                ]
            ),
            prefer_problem_balance=bool(
                self.config.raw["pair_selection"][
                    "prefer_problem_distribution_balance"
                ]
            ),
        )
        quotas = PairLabelQuotaPlanner().plan(partition, selection_config)
        selector = PairFinalSelector()
        selected_pairs = []
        for index, quota in enumerate(quotas):
            split_pairs = {
                "train": partition.train_pairs,
                "validation": partition.validation_pairs,
                "test": partition.test_pairs,
            }[quota.split]
            selected_pairs.extend(
                selector.select(
                    split_pairs,
                    quota,
                    seed=self.config.random_seed + index,
                    prefer_endpoint_diversity=(
                        selection_config.prefer_endpoint_diversity
                    ),
                    prefer_problem_balance=(
                        selection_config.prefer_problem_balance
                    ),
                )
            )
        selected_tuple = tuple(
            sorted(selected_pairs, key=lambda pair: pair.pair_id)
        )
        self._selection_result, report = PairSelectionResultAssembler().assemble(
            partition,
            quotas,
            selected_tuple,
            selector_version=selection_config.selector_version,
            seed=self.config.random_seed,
        )
        self._selected_pairs = selected_tuple
        paths = self.store.expected_output_paths("selection")
        persist_verified_json(
            paths["selected_pairs"],
            {
                "schema_version": "selected-pairs/1.0.0",
                "pairs": [
                    self._pair_to_dict(pair) for pair in selected_tuple
                ],
            },
        )
        report_payload = report.to_dict()
        report_payload["schema_version"] = "pair-selection-report/1.0.0"
        persist_verified_json(paths["selection_report"], report_payload)
        outputs = self.store.publish_stage(
            stage="selection",
            inputs=inputs,
            outputs=paths,
            outcome=(
                "PARTIAL"
                if report.status is PairSelectionStatus.WARNING
                else "SUCCESS"
            ),
            counts={
                "selected_pairs": len(selected_tuple),
                "unmet_quota": report.total_unmet_quota_count,
            },
        )
        return {
            "status": (
                "PARTIAL"
                if report.status is PairSelectionStatus.WARNING
                else "SUCCESS"
            ),
            "counts": {
                "selected_pairs": len(selected_tuple),
                "unmet_quota": report.total_unmet_quota_count,
            },
            "inputs": self._artifact_refs(inputs.values()),
            "outputs": self._artifact_refs(outputs.values()),
        }

    def _validation(self) -> Mapping[str, Any]:
        inputs = self.store.verify_stage_inputs("validation")
        selected_pairs = self._pairs_from_payload(
            read_json_object(Path(inputs["selected_pairs"].path))
        )
        registry_rows = VariantRegistry(self.config.registry_path).read_all()
        originals_by_id = {
            record.sample_id: record
            for record in self._canonical_metadata
        }
        variants = adapt_variant_registry_records(
            registry_rows,
            originals_by_id=originals_by_id,
            source_root=self.config.source_root,
        )
        canonical_metadata = (
            *self._canonical_metadata,
            *variants,
        )
        if self._selection_result is None:
            raise RuntimeError(
                "Final validation requires the completed selection result."
            )
        validator = FinalDatasetValidator(FinalDatasetValidationConfig())
        report = validator.validate(
            selected_pairs,
            self._selection_result,
            canonical_metadata=canonical_metadata,
            config_fingerprint=self.config.fingerprint,
        )
        self._validation_report = report
        paths = self.store.expected_output_paths("validation")
        payload = self._validation_report_to_dict(report)
        persist_verified_json(paths["validation_report"], payload)
        counts = {
            "pairs_validated": report.total_pairs,
            "validation_issues": len(report.issues),
        }
        status = {
            FinalDatasetValidationStatus.PASS: "SUCCESS",
            FinalDatasetValidationStatus.WARNING: "PARTIAL",
            FinalDatasetValidationStatus.FAIL: "FAILED",
        }[report.status]
        errors = tuple(
            {
                "error_type": issue.code,
                "message": issue.message,
                "stage": "validation",
            }
            for issue in report.issues
        )
        outputs = self.store.publish_stage(
            stage="validation",
            inputs=inputs,
            outputs=paths,
            outcome=status,
            counts=counts,
            errors=errors,
        )
        if report.status is FinalDatasetValidationStatus.FAIL:
            return {
                "status": "FAILED",
                "counts": counts,
                "inputs": self._artifact_refs(inputs.values()),
                "outputs": self._artifact_refs(outputs.values()),
                "error": {
                    "error_type": "FinalDatasetValidationFailed",
                    "message": (
                        "Final dataset validation failed; export is blocked."
                    ),
                    "stage": "validation",
                },
                "errors": errors,
            }
        if report.status is FinalDatasetValidationStatus.WARNING:
            return {
                "status": "PARTIAL",
                "counts": counts,
                "inputs": self._artifact_refs(inputs.values()),
                "outputs": self._artifact_refs(outputs.values()),
                "errors": (
                    *errors,
                    {
                        "error_type": "ValidationWarning",
                        "stage": "validation",
                        "message": (
                            "Validation warnings are not exportable under "
                            "the strict artifact contract."
                        ),
                    },
                ),
            }
        return {
            "counts": counts,
            "inputs": self._artifact_refs(inputs.values()),
            "outputs": self._artifact_refs(outputs.values()),
        }

    def _export(self) -> Mapping[str, Any]:
        if self._validation_report is None:
            raise RuntimeError("Export requires an in-memory validation result.")
        inputs = self.store.verify_stage_inputs("export")
        result = FinalDatasetExporter.export_csv(
            self._selected_pairs,
            self._validation_report,
            destination=self.config.final_dataset_path,
            authorized_root=self.config.final_dataset_path.parent,
            collision_mode=CollisionMode.REPLACE,
            config_fingerprint=self.config.fingerprint,
            contract_version=FINAL_DATASET_CONTRACT_VERSION,
            allow_warnings=bool(
                self.config.raw["release"]["allow_validation_warnings"]
            ),
        )
        self._export_verified = bool(
            result.status is PersistenceStatus.COMMITTED
            and result.commit_state is CommitState.COMMITTED
            and result.verification_state is VerificationState.PASSED
            and result.verified
        )
        status = (
            "PARTIAL"
            if result.status is PersistenceStatus.COMMITTED_WITH_WARNINGS
            else "SUCCESS"
        )
        errors = tuple(
            {
                "error_type": "PersistenceWarning",
                "message": str(error),
                "stage": "export",
            }
            for error in result.secondary_errors
        )
        counts = {"pairs_exported": len(self._selected_pairs)}
        outputs = self.store.publish_stage(
            stage="export",
            inputs=inputs,
            outputs=self.store.expected_output_paths("export"),
            outcome=status,
            counts=counts,
            errors=errors,
        )
        return {
            "status": status,
            "counts": counts,
            "inputs": self._artifact_refs(inputs.values()),
            "outputs": self._artifact_refs(outputs.values()),
            "persistence_status": result.status.value,
            "errors": errors,
        }

    def _manifest(self) -> Mapping[str, Any]:
        inputs = self.store.verify_stage_inputs("manifest")
        self._manifest_inputs = inputs
        release = self._release_manifest_payload(
            inputs["final_dataset"],
            inputs["validation_report"],
        )
        release_state = release["status"]
        report_status = self._overall_status()
        report = self._report_payload(
            status=report_status,
            release_state=release_state,
            errors=self.errors,
        )
        paths = self.store.expected_output_paths("manifest")
        persist_verified_json(paths["pipeline_report"], report)
        persist_verified_json(paths["release_manifest"], release)
        self._manifest_outcome = {
            "READY": "SUCCESS",
            "PARTIAL": "PARTIAL",
            "FAILED": "FAILED",
        }[release_state]
        self._manifest_counts = {
            "release_artifacts": 1,
            "pairs_released": len(self._selected_pairs),
        }
        outputs = self.store.publish_stage(
            stage="manifest",
            inputs=inputs,
            outputs=paths,
            outcome=self._manifest_outcome,
            counts=self._manifest_counts,
        )
        return {
            "status": self._manifest_outcome,
            "counts": self._manifest_counts,
            "inputs": self._artifact_refs(inputs.values()),
            "outputs": self._artifact_refs(outputs.values()),
        }

    def _finalize_manifest_report(self) -> None:
        if self._manifest_inputs is None:
            raise RuntimeError("Manifest inputs were not retained.")
        payload = self._report_payload(
            status=self._overall_status(),
            release_state=self._release_state(),
            errors=self.errors,
        )
        paths = self.store.expected_output_paths("manifest")
        persist_verified_json(paths["pipeline_report"], payload)
        outputs = self.store.publish_stage(
            stage="manifest",
            inputs=self._manifest_inputs,
            outputs=paths,
            outcome=getattr(self, "_manifest_outcome", "SUCCESS"),
            counts=getattr(
                self,
                "_manifest_counts",
                {"release_artifacts": 1},
            ),
        )
        stage = self.stages[-1]
        self.stages[-1] = PipelineStageResult(
            stage=stage.stage,
            status=stage.status,
            started_at=stage.started_at,
            finished_at=stage.finished_at,
            duration_ms=stage.duration_ms,
            counts=stage.counts,
            inputs=stage.inputs,
            outputs=self._artifact_refs(outputs.values()),
            error=stage.error,
            resumed=stage.resumed,
        )

    def _read_duplicate_groups(self) -> dict[str, str | None]:
        path = self.config.metadata_path.parent / "duplicate_groups.csv"
        result: dict[str, str | None] = {
            record.sample_id: None for record in self._canonical_metadata
        }
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as file:
                for row in csv.DictReader(file):
                    group_id = row.get("duplicate_group_id", "")
                    for sample_id in json.loads(row["sample_ids"]):
                        if sample_id not in result:
                            raise ValueError(
                                "Duplicate-group artifact references an "
                                f"unknown sample: {sample_id!r}."
                            )
                        result[sample_id] = group_id
        except (OSError, UnicodeError, csv.Error, KeyError, json.JSONDecodeError) as exc:
            raise ValueError(
                f"Cannot read verified duplicate-group artifact: {path}."
            ) from exc
        return result

    def _release_manifest_payload(
        self,
        final_dataset: PipelineArtifact,
        validation_artifact: PipelineArtifact,
    ) -> dict[str, Any]:
        if self._validation_report is None:
            raise RuntimeError(
                "Release manifest requires the validated report."
            )
        artifact_references: dict[str, dict[str, str]] = {}
        input_hashes = []
        output_hashes = []
        stage_snapshots = []
        for stage in self.stages:
            if stage.stage == "manifest":
                continue
            stage_inputs = sorted(
                (dict(item) for item in stage.inputs),
                key=lambda item: (item["name"], item["artifact_id"]),
            )
            stage_outputs = sorted(
                (dict(item) for item in stage.outputs),
                key=lambda item: (item["name"], item["artifact_id"]),
            )
            for refs, hashes in (
                (stage_inputs, input_hashes),
                (stage_outputs, output_hashes),
            ):
                for reference in refs:
                    artifact_references[reference["artifact_id"]] = reference
                    hashes.append(
                        {
                            "stage": stage.stage,
                            "artifact_id": reference["artifact_id"],
                            "name": reference["name"],
                            "sha256": reference["sha256"],
                        }
                    )
            stage_snapshots.append(
                {
                    "stage": stage.stage,
                    "status": stage.status,
                    "counts": dict(sorted(stage.counts.items())),
                    "inputs": stage_inputs,
                    "outputs": stage_outputs,
                }
            )

        validation_reference = {
            **validation_artifact.to_dict(),
            "status": self._validation_report.status.value,
            "dataset_fingerprint": (
                self._validation_report.dataset_fingerprint
            ),
            "contract_version": self._validation_report.contract_version,
            "config_fingerprint": (
                self._validation_report.config_fingerprint
            ),
        }
        final_dataset_reference = final_dataset.to_dict()
        artifact_references[final_dataset.artifact_id] = (
            self._artifact_reference(final_dataset)
        )
        artifact_references[validation_artifact.artifact_id] = (
            self._artifact_reference(validation_artifact)
        )
        return {
            "schema_version": RELEASE_MANIFEST_SCHEMA_VERSION,
            "status": self._release_state(),
            "dataset_identity": self.config.dataset_identity,
            "dataset_schema_version": FINAL_DATASET_CONTRACT_VERSION,
            "config_fingerprint": self.config.fingerprint,
            "random_seed": self.config.random_seed,
            "final_dataset": final_dataset_reference,
            "validation_report": validation_reference,
            "validation_fingerprint": (
                self._validation_report.dataset_fingerprint
            ),
            "stage_counts": {
                **{
                    stage["stage"]: stage["counts"]
                    for stage in stage_snapshots
                },
                "manifest": {
                    "release_artifacts": 1,
                    "pairs_released": len(self._selected_pairs),
                },
            },
            "final_counts": {
                "pairs": len(self._selected_pairs),
                "positive_pairs": sum(
                    pair.label == 1 for pair in self._selected_pairs
                ),
                "negative_pairs": sum(
                    pair.label == 0 for pair in self._selected_pairs
                ),
            },
            "input_hashes": sorted(
                input_hashes,
                key=lambda item: (
                    item["stage"],
                    item["name"],
                    item["artifact_id"],
                ),
            ),
            "output_hashes": sorted(
                output_hashes,
                key=lambda item: (
                    item["stage"],
                    item["name"],
                    item["artifact_id"],
                ),
            ),
            "stages": stage_snapshots,
            "artifact_references": sorted(
                artifact_references.values(),
                key=lambda item: (
                    item["producer_stage"],
                    item["name"],
                    item["artifact_id"],
                ),
            ),
            "integrity_gate": (
                "PASS"
                if (
                    self._export_verified
                    and self._validation_report.status
                    is FinalDatasetValidationStatus.PASS
                    and not self._recovery_failed
                )
                else "FAILED"
            ),
        }

    @staticmethod
    def _artifact_reference(
        artifact: PipelineArtifact,
    ) -> dict[str, str]:
        return {
            "artifact_id": artifact.artifact_id,
            "name": artifact.name,
            "path": artifact.path,
            "sha256": artifact.sha256,
            "schema_version": artifact.schema_version,
            "producer_stage": artifact.producer_stage,
            "dataset_identity": artifact.dataset_identity,
            "pipeline_fingerprint": artifact.pipeline_fingerprint,
            "kind": artifact.kind,
        }

    @staticmethod
    def _pair_to_dict(pair: PairRecord) -> dict[str, Any]:
        return {
            "pair_id": pair.pair_id,
            "sample_a_id": pair.sample_a_id,
            "sample_b_id": pair.sample_b_id,
            "label": pair.label,
            "pair_type": pair.pair_type.value,
            "split": pair.split.value,
            "source_a_id": pair.source_a_id,
            "source_b_id": pair.source_b_id,
            "problem_a_id": pair.problem_a_id,
            "problem_b_id": pair.problem_b_id,
            "generation_method": pair.generation_method,
            "created_seed": pair.created_seed,
            "language": pair.language,
        }

    @staticmethod
    def _pairs_from_payload(payload: Mapping[str, Any]) -> tuple[PairRecord, ...]:
        if not isinstance(payload.get("pairs"), list):
            raise ValueError("Pair stage artifact has no pair list.")
        allowed = {field.name for field in fields(PairRecord)}
        pairs = []
        for row in payload["pairs"]:
            if not isinstance(row, dict) or set(row) != allowed:
                raise ValueError("Pair stage artifact contains an invalid row.")
            values = dict(row)
            values["pair_type"] = PairType(values["pair_type"])
            values["split"] = PairSplit(values["split"])
            pairs.append(PairRecord(**values))
        return tuple(pairs)

    @staticmethod
    def _validation_report_to_dict(
        report: FinalDatasetValidationReport,
    ) -> dict[str, Any]:
        return {
            "schema_version": VALIDATION_REPORT_SCHEMA_VERSION,
            "status": report.status.value,
            "dataset_fingerprint": report.dataset_fingerprint,
            "contract_version": report.contract_version,
            "config_fingerprint": report.config_fingerprint,
            "total_pairs": report.total_pairs,
            "positive_count": report.positive_count,
            "negative_count": report.negative_count,
            "issues": [
                {
                    "code": issue.code,
                    "message": issue.message,
                    "severity": issue.severity.value,
                    "pair_id": issue.pair_id,
                    "field": issue.field,
                    "details": dict(issue.details),
                }
                for issue in report.issues
            ],
        }

    @staticmethod
    def _artifact_refs(
        artifacts: Iterable[PipelineArtifact],
    ) -> tuple[dict[str, str], ...]:
        return tuple(
            E2EPipelineOrchestrator._artifact_reference(artifact)
            for artifact in artifacts
        )

    def _overall_status(self) -> str:
        if self._recovery_failed:
            return "FAILED"
        if any(stage.status == "FAILED" for stage in self.stages):
            return "FAILED"
        if self.errors:
            return "PARTIAL"
        if any(stage.status == "PARTIAL" for stage in self.stages):
            return "PARTIAL"
        return "SUCCESS"

    def _release_state(self) -> str:
        pipeline_status = self._overall_status()
        if pipeline_status == "FAILED":
            return "FAILED"
        mandatory_stages = (
            "source_split",
            "sample_loading",
            "variant_generation",
            "pair_generation",
            "pair_assembly",
            "selection",
            "validation",
            "export",
        )
        stage_statuses = {
            stage.stage: stage.status
            for stage in self.stages
        }
        if (
            any(
                stage_statuses.get(stage) != "SUCCESS"
                for stage in mandatory_stages
            )
            or self._validation_report is None
            or self._validation_report.status
            is not FinalDatasetValidationStatus.PASS
            or not self._export_verified
            or self.errors
        ):
            return "PARTIAL"
        return "READY"

    def _recovery_diagnostics(self) -> list[dict[str, Any]]:
        return [
            {
                "directory": str(report.directory),
                "succeeded": report.succeeded,
                "transactions": [
                    {
                        "transaction_id": item.transaction_id,
                        "destination": str(item.destination),
                        "previous_state": item.previous_state.value,
                        "recovered_state": item.recovered_state.value,
                        "classification": item.classification.value,
                    }
                    for item in report.transactions
                ],
                "orphan_files": [
                    str(path) for path in report.orphan_files
                ],
                "cleanup_outcomes": [
                    {
                        "path": str(item.path),
                        "outcome": item.outcome.value,
                        "reason": item.reason or "",
                    }
                    for item in report.cleanup_outcomes
                ],
                "unresolved": [str(path) for path in report.unresolved],
                "error": report.error or "",
            }
            for report in self._recovery_reports
        ]

    def _report_payload(
        self,
        *,
        status: str,
        release_state: str,
        errors: Iterable[Mapping[str, str]],
    ) -> dict[str, Any]:
        stage_payloads = []
        for stage in self.stages:
            stage_payload = stage.to_dict()
            if stage.stage == "manifest":
                stage_payload["outputs"] = [
                    {
                        "name": item["name"],
                        "path": item["path"],
                        "schema_version": item["schema_version"],
                        "producer_stage": item["producer_stage"],
                    }
                    for item in stage_payload["outputs"]
                ]
            stage_payloads.append(stage_payload)
        return {
            "schema_version": PIPELINE_REPORT_SCHEMA_VERSION,
            "run_id": self._run_id,
            "status": status,
            "release_state": release_state,
            "config_fingerprint": self.config.fingerprint,
            "dataset_identity": self.config.dataset_identity,
            "random_seed": self.config.random_seed,
            "report_path": str(self.config.pipeline_report_path),
            "stage_order": list(_STAGE_ORDER),
            "stages": stage_payloads,
            "recovery": self._recovery_diagnostics(),
            "errors": [dict(error) for error in errors],
        }

    def _finish(self, *, persist_report: bool = True) -> PipelineRunResult:
        status = self._overall_status()
        release_state = self._release_state()
        report_path = self.config.pipeline_report_path
        manifest_completed = bool(
            self.stages
            and self.stages[-1].stage == "manifest"
            and self.stages[-1].status in {"SUCCESS", "PARTIAL"}
        )
        if not manifest_completed and persist_report:
            report_path = report_path.with_name(
                f"{report_path.stem}.{self._run_id}{report_path.suffix}"
            )
            try:
                persist_verified_json(
                    report_path,
                    self._report_payload(
                        status=status,
                        release_state=release_state,
                        errors=self.errors,
                    ),
                )
            except Exception as exc:
                self.errors.append(
                    {
                        "error_type": type(exc).__name__,
                        "message": f"Cannot persist pipeline report: {exc}",
                        "stage": "manifest",
                    }
                )
                status = self._overall_status()
        return PipelineRunResult(
            status=status,
            run_id=self._run_id,
            config_fingerprint=self.config.fingerprint,
            stages=tuple(self.stages),
            errors=tuple(self.errors),
            report_path=report_path,
            release_state=release_state,
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run the verified end-to-end dataset pipeline."
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/pair_generation_config.json"),
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        config = UnifiedPipelineConfig.load(args.config)
        result = E2EPipelineOrchestrator(config).run()
    except Exception as exc:
        print(f"Pipeline startup failed: {type(exc).__name__}: {exc}")
        return 1
    print(f"Pipeline status: {result.status}")
    print(f"Pipeline report: {result.report_path}")
    for stage in result.stages:
        print(
            f"{stage.stage}: {stage.status} "
            f"({stage.duration_ms} ms)"
        )
    for error in result.errors:
        print(
            f"Error [{error.get('stage', 'pipeline')}] "
            f"{error.get('error_type', 'PipelineError')}: "
            f"{error.get('message', '')}"
        )
    return {"SUCCESS": 0, "PARTIAL": 2, "FAILED": 1}[result.status]


if __name__ == "__main__":
    raise SystemExit(main())
