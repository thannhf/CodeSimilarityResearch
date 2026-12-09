from __future__ import annotations

import csv
import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping

from src.data.canonical_metadata import (
    CANONICAL_METADATA_FIELDS,
    CANONICAL_SCHEMA_VERSION,
)
from src.data.unified_pipeline_config import UnifiedPipelineConfig
from src.data.variant_registry import VARIANT_REGISTRY_COLUMNS
from src.safety.safe_persistence import (
    CollisionMode,
    PersistenceStatus,
    SafePersistence,
    PersistenceRecoveryReport,
    recover_transaction_journals,
)


MANIFEST_SCHEMA_VERSION = "1.1.0"
SOURCE_SPLITS_SCHEMA_VERSION = "source-splits/1.0.0"
DUPLICATE_GROUPS_SCHEMA_VERSION = "duplicate-groups/1.0.0"
SPLIT_REPORT_SCHEMA_VERSION = "source-split-report/1.0.0"
VARIANT_REGISTRY_SCHEMA_VERSION = "variant-registry/1.0.0"
VARIANT_SOURCE_TREE_SCHEMA_VERSION = "variant-source-tree/1.0.0"
VARIANT_REPORT_SCHEMA_VERSION = "variant-generation-summary/1.0.0"
SAMPLE_INDEX_SCHEMA_VERSION = "loaded-samples/1.0.0"
PAIR_CANDIDATES_SCHEMA_VERSION = "pair-candidates/1.0.0"
PAIR_GENERATION_REPORT_SCHEMA_VERSION = "pair-generation-report/1.0.0"
ASSEMBLED_PAIRS_SCHEMA_VERSION = "assembled-pairs/1.0.0"
ASSEMBLY_REPORT_SCHEMA_VERSION = "pair-assembly-report/1.0.0"
SELECTED_PAIRS_SCHEMA_VERSION = "selected-pairs/1.0.0"
SELECTION_REPORT_SCHEMA_VERSION = "pair-selection-report/1.0.0"
VALIDATION_REPORT_SCHEMA_VERSION = "final-validation-report/1.1.0"
FINAL_DATASET_SCHEMA_VERSION = "final-pair-dataset/1.0.0"
PIPELINE_REPORT_SCHEMA_VERSION = "pipeline-run-report/1.1.0"
RELEASE_MANIFEST_SCHEMA_VERSION = "final-dataset-manifest/1.1.0"
_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")
_RECORD_FIELDS = {
    "artifact_id",
    "name",
    "path",
    "sha256",
    "schema_version",
    "producer_stage",
    "dataset_identity",
    "pipeline_fingerprint",
    "kind",
}
_MANIFEST_FIELDS = {
    "manifest_schema_version",
    "dataset_identity",
    "pipeline_fingerprint",
    "artifacts",
    "stage_runs",
}
_STAGE_RUN_FIELDS = {
    "run_id",
    "stage",
    "status",
    "outcome",
    "config_fingerprint",
    "inputs",
    "outputs",
    "counts",
    "errors",
}
_SOURCE_SPLIT_FIELDS = (
    "sample_id",
    "problem_id",
    "split",
    "seed",
    "method",
    "duplicate_group_id",
    "split_version",
    "content_sha256",
)
_DUPLICATE_GROUP_FIELDS = (
    "duplicate_group_id",
    "content_sha256",
    "sample_count",
    "sample_ids",
)


class PipelineArtifactError(ValueError):
    """A pipeline artifact is missing, stale, or incompatible."""


def _is_sha256(value: Any) -> bool:
    return isinstance(value, str) and _SHA256_PATTERN.fullmatch(value) is not None


@dataclass(frozen=True)
class PipelineArtifact:
    artifact_id: str
    name: str
    path: str
    sha256: str
    schema_version: str
    producer_stage: str
    dataset_identity: str
    pipeline_fingerprint: str
    kind: str

    def to_dict(self) -> dict[str, str]:
        return {
            "artifact_id": self.artifact_id,
            "name": self.name,
            "path": self.path,
            "sha256": self.sha256,
            "schema_version": self.schema_version,
            "producer_stage": self.producer_stage,
            "dataset_identity": self.dataset_identity,
            "pipeline_fingerprint": self.pipeline_fingerprint,
            "kind": self.kind,
        }


@dataclass(frozen=True)
class _ArtifactRequirement:
    producer_stage: str
    schema_versions: frozenset[str]


@dataclass(frozen=True)
class PipelineStageCheckpoint:
    stage: str
    outcome: str
    counts: Mapping[str, int]
    errors: tuple[Mapping[str, str], ...]
    inputs: tuple[PipelineArtifact, ...]
    outputs: tuple[PipelineArtifact, ...]


@dataclass(frozen=True)
class _StageContract:
    inputs: Mapping[str, _ArtifactRequirement]
    outputs: Mapping[str, str]


_METADATA_SCHEMA_VERSIONS = frozenset(
    {
        f"canonical-metadata/{CANONICAL_SCHEMA_VERSION}",
        "legacy-sample-metadata/1.0.0",
    }
)

_STAGE_CONTRACTS = {
    "source_split": _StageContract(
        inputs={
            "source_metadata": _ArtifactRequirement(
                "dataset_input",
                _METADATA_SCHEMA_VERSIONS,
            ),
        },
        outputs={
            "source_splits": SOURCE_SPLITS_SCHEMA_VERSION,
            "duplicate_groups": DUPLICATE_GROUPS_SCHEMA_VERSION,
            "split_report": SPLIT_REPORT_SCHEMA_VERSION,
        },
    ),
    "variant_generation": _StageContract(
        inputs={
            "sample_index": _ArtifactRequirement(
                "sample_loading",
                frozenset({SAMPLE_INDEX_SCHEMA_VERSION}),
            ),
        },
        outputs={
            "variant_sources": VARIANT_SOURCE_TREE_SCHEMA_VERSION,
            "variant_registry": VARIANT_REGISTRY_SCHEMA_VERSION,
            "variant_report": VARIANT_REPORT_SCHEMA_VERSION,
        },
    ),
    "sample_loading": _StageContract(
        inputs={
            "source_metadata": _ArtifactRequirement(
                "dataset_input",
                _METADATA_SCHEMA_VERSIONS,
            ),
            "source_splits": _ArtifactRequirement(
                "source_split",
                frozenset({SOURCE_SPLITS_SCHEMA_VERSION}),
            ),
        },
        outputs={"sample_index": SAMPLE_INDEX_SCHEMA_VERSION},
    ),
    "pair_generation": _StageContract(
        inputs={
            "sample_index": _ArtifactRequirement(
                "sample_loading",
                frozenset({SAMPLE_INDEX_SCHEMA_VERSION}),
            ),
            "variant_sources": _ArtifactRequirement(
                "variant_generation",
                frozenset({VARIANT_SOURCE_TREE_SCHEMA_VERSION}),
            ),
            "variant_registry": _ArtifactRequirement(
                "variant_generation",
                frozenset({VARIANT_REGISTRY_SCHEMA_VERSION}),
            ),
            "source_splits": _ArtifactRequirement(
                "source_split",
                frozenset({SOURCE_SPLITS_SCHEMA_VERSION}),
            ),
            "duplicate_groups": _ArtifactRequirement(
                "source_split",
                frozenset({DUPLICATE_GROUPS_SCHEMA_VERSION}),
            ),
        },
        outputs={
            "pair_candidates": PAIR_CANDIDATES_SCHEMA_VERSION,
            "pair_generation_report": PAIR_GENERATION_REPORT_SCHEMA_VERSION,
        },
    ),
    "pair_assembly": _StageContract(
        inputs={
            "pair_candidates": _ArtifactRequirement(
                "pair_generation",
                frozenset({PAIR_CANDIDATES_SCHEMA_VERSION}),
            ),
        },
        outputs={
            "assembled_pairs": ASSEMBLED_PAIRS_SCHEMA_VERSION,
            "assembly_report": ASSEMBLY_REPORT_SCHEMA_VERSION,
        },
    ),
    "selection": _StageContract(
        inputs={
            "assembled_pairs": _ArtifactRequirement(
                "pair_assembly",
                frozenset({ASSEMBLED_PAIRS_SCHEMA_VERSION}),
            ),
        },
        outputs={
            "selected_pairs": SELECTED_PAIRS_SCHEMA_VERSION,
            "selection_report": SELECTION_REPORT_SCHEMA_VERSION,
        },
    ),
    "validation": _StageContract(
        inputs={
            "selected_pairs": _ArtifactRequirement(
                "selection",
                frozenset({SELECTED_PAIRS_SCHEMA_VERSION}),
            ),
            "source_metadata": _ArtifactRequirement(
                "dataset_input",
                _METADATA_SCHEMA_VERSIONS,
            ),
            "source_splits": _ArtifactRequirement(
                "source_split",
                frozenset({SOURCE_SPLITS_SCHEMA_VERSION}),
            ),
            "variant_registry": _ArtifactRequirement(
                "variant_generation",
                frozenset({VARIANT_REGISTRY_SCHEMA_VERSION}),
            ),
        },
        outputs={"validation_report": VALIDATION_REPORT_SCHEMA_VERSION},
    ),
    "export": _StageContract(
        inputs={
            "selected_pairs": _ArtifactRequirement(
                "selection",
                frozenset({SELECTED_PAIRS_SCHEMA_VERSION}),
            ),
            "validation_report": _ArtifactRequirement(
                "validation",
                frozenset({VALIDATION_REPORT_SCHEMA_VERSION}),
            ),
        },
        outputs={"final_dataset": FINAL_DATASET_SCHEMA_VERSION},
    ),
    "manifest": _StageContract(
        inputs={
            "final_dataset": _ArtifactRequirement(
                "export",
                frozenset({FINAL_DATASET_SCHEMA_VERSION}),
            ),
            "validation_report": _ArtifactRequirement(
                "validation",
                frozenset({VALIDATION_REPORT_SCHEMA_VERSION}),
            ),
        },
        outputs={
            "pipeline_report": PIPELINE_REPORT_SCHEMA_VERSION,
            "release_manifest": RELEASE_MANIFEST_SCHEMA_VERSION,
        },
    ),
}

_STAGE_DEPENDENCIES = {
    "source_split": (),
    "sample_loading": ("source_split",),
    "variant_generation": ("sample_loading",),
    "pair_generation": ("variant_generation",),
    "pair_assembly": ("pair_generation",),
    "selection": ("pair_assembly",),
    "validation": ("selection",),
    "export": ("validation",),
    "manifest": ("export",),
}

_STAGE_CHECKPOINT_ORDER = (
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

_DOWNSTREAM_STAGES = {
    stage: frozenset(
        downstream
        for downstream, dependencies in _STAGE_DEPENDENCIES.items()
        if stage in dependencies
    )
    for stage in _STAGE_CONTRACTS
}


class PipelineArtifactStore:
    """Verifies and records artifacts exchanged between pipeline stages."""

    def __init__(self, config: UnifiedPipelineConfig) -> None:
        self.config = config
        self.manifest_path = config.pipeline_manifest_path

    @staticmethod
    def detect_source_metadata_schema(path: Path | str) -> str:
        metadata_path = Path(path)
        if metadata_path.is_symlink() or not metadata_path.is_file():
            raise PipelineArtifactError(
                f"Source metadata is not a regular file: {metadata_path}"
            )
        try:
            with metadata_path.open(
                "r",
                encoding="utf-8-sig",
                newline="",
            ) as file:
                reader = csv.DictReader(file)
                fieldnames = set(reader.fieldnames or ())
                if not fieldnames:
                    raise PipelineArtifactError(
                        f"Source metadata has no header: {metadata_path}"
                    )
                if set(CANONICAL_METADATA_FIELDS).issubset(fieldnames):
                    versions = {
                        row.get("schema_version", "")
                        for row in reader
                    }
                    if versions != {CANONICAL_SCHEMA_VERSION}:
                        raise PipelineArtifactError(
                            "Canonical source metadata has missing or "
                            "incompatible schema versions."
                        )
                    return (
                        f"canonical-metadata/"
                        f"{CANONICAL_SCHEMA_VERSION}"
                    )
        except (OSError, UnicodeError, csv.Error) as exc:
            raise PipelineArtifactError(
                f"Cannot inspect source metadata: {metadata_path}"
            ) from exc
        return "legacy-sample-metadata/1.0.0"

    def capture_source_metadata(self) -> PipelineArtifact:
        return self._capture(
            name="source_metadata",
            path=self.config.metadata_path,
            schema_version=self.detect_source_metadata_schema(
                self.config.metadata_path
            ),
            producer_stage="dataset_input",
        )

    def prepare_source_split(self) -> PipelineArtifact:
        self._load_manifest(required=False)
        return self.capture_source_metadata()

    def expected_output_paths(self, stage: str) -> dict[str, Path]:
        self._contract(stage)
        return self._expected_paths(stage)

    def recover_persistence_transactions(
        self,
    ) -> tuple[PersistenceRecoveryReport, ...]:
        directories: set[Path] = set()
        for stage in _STAGE_CHECKPOINT_ORDER:
            for name, path in self._expected_paths(stage).items():
                if name == "variant_sources":
                    directory = path
                    if directory.exists():
                        if directory.is_symlink() or not directory.is_dir():
                            raise PipelineArtifactError(
                                "Variant source output must be a regular "
                                "directory before recovery."
                            )
                        try:
                            for child in directory.rglob("*"):
                                if child.is_symlink():
                                    continue
                                if child.is_dir():
                                    directories.add(child.absolute())
                        except OSError as exc:
                            raise PipelineArtifactError(
                                "Cannot enumerate variant output directories "
                                "for persistence recovery."
                            ) from exc
                else:
                    directory = path.parent
                directories.add(directory.absolute())
        return tuple(
            recover_transaction_journals(directory)
            for directory in sorted(directories, key=str)
        )

    def stage_checkpoint(
        self,
        stage: str,
    ) -> PipelineStageCheckpoint | None:
        self._contract(stage)
        if not self.manifest_path.exists():
            self._reject_untracked_existing_outputs(stage)
            return None

        manifest = self._load_manifest(required=True)
        assert manifest is not None
        stage_runs = manifest["stage_runs"]
        record = stage_runs.get(stage)
        stage_index = _STAGE_CHECKPOINT_ORDER.index(stage)
        later_checkpoints = set(_STAGE_CHECKPOINT_ORDER[stage_index + 1 :])
        if record is None:
            if later_checkpoints.intersection(stage_runs):
                raise PipelineArtifactError(
                    f"Checkpoint for {stage} is missing while a downstream "
                    "checkpoint exists."
                )
            unowned_outputs = set(self._contract(stage).outputs).intersection(
                manifest["artifacts"]
            )
            if unowned_outputs:
                raise PipelineArtifactError(
                    f"{stage} has registered outputs without a stage "
                    "checkpoint."
                )
            self._reject_untracked_existing_outputs(stage)
            return None

        inputs = self.verify_stage_inputs(stage)
        artifacts = self._artifacts_from_manifest(manifest)
        outputs = {
            name: artifacts[name]
            for name in record["outputs"]
        }
        return PipelineStageCheckpoint(
            stage=stage,
            outcome=record["outcome"],
            counts=dict(record["counts"]),
            errors=tuple(dict(error) for error in record["errors"]),
            inputs=tuple(inputs.values()),
            outputs=tuple(outputs.values()),
        )

    def verify_stage_inputs(
        self,
        stage: str,
    ) -> dict[str, PipelineArtifact]:
        contract = self._contract(stage)
        manifest = self._load_manifest(required=True)
        artifacts = self._artifacts_from_manifest(manifest)
        stage_runs = manifest["stage_runs"]

        for predecessor in _STAGE_DEPENDENCIES[stage]:
            predecessor_run = stage_runs.get(predecessor)
            if (
                predecessor_run is None
                or predecessor_run["status"] != "COMPLETED"
                or predecessor_run["outcome"] == "FAILED"
            ):
                raise PipelineArtifactError(
                    f"{stage} requires a completed {predecessor} stage."
                )
            self._verify_stage_run_links(
                predecessor_run,
                artifacts,
                _STAGE_CONTRACTS[predecessor],
            )
            for name in predecessor_run["outputs"]:
                self._verify_live_artifact(artifacts[name])

        verified: dict[str, PipelineArtifact] = {}
        for name, requirement in contract.inputs.items():
            artifact = artifacts.get(name)
            if artifact is None:
                raise PipelineArtifactError(
                    f"Required input artifact is not registered: {name}."
                )
            self._verify_artifact_contract(
                artifact,
                name=name,
                requirement=requirement,
            )
            self._verify_live_artifact(artifact)
            verified[name] = artifact
        if stage == "export":
            validation = self._read_json_artifact(
                verified["validation_report"]
            )
            if validation.get("status") != "PASS":
                raise PipelineArtifactError(
                    "Export requires a passing final validation report."
                )

        stage_run = stage_runs.get(stage)
        if stage_run is not None:
            if stage_run["config_fingerprint"] != self.config.fingerprint:
                raise PipelineArtifactError(
                    f"Existing {stage} outputs were produced with a "
                    "different effective configuration."
                )
            self._verify_stage_run_links(
                stage_run,
                artifacts,
                contract,
            )
            expected_inputs = {
                name: artifact.artifact_id
                for name, artifact in verified.items()
            }
            if stage_run["inputs"] != expected_inputs:
                raise PipelineArtifactError(
                    f"Existing {stage} outputs were produced from stale "
                    "inputs."
                )
            self._verify_existing_outputs(
                stage,
                stage_run,
                artifacts,
            )
        else:
            self._reject_untracked_existing_outputs(stage)
        return verified

    def publish_stage(
        self,
        *,
        stage: str,
        inputs: Mapping[str, PipelineArtifact],
        outputs: Mapping[str, Path | str],
        outcome: str = "SUCCESS",
        counts: Mapping[str, int] | None = None,
        errors: tuple[Mapping[str, str], ...] = (),
    ) -> dict[str, PipelineArtifact]:
        contract = self._contract(stage)
        if outcome not in {"SUCCESS", "PARTIAL", "FAILED"}:
            raise PipelineArtifactError(
                f"{stage} checkpoint outcome is invalid."
            )
        checkpoint_counts = dict(counts or {})
        if any(
            not isinstance(name, str)
            or not name
            or type(value) is not int
            or value < 0
            for name, value in checkpoint_counts.items()
        ):
            raise PipelineArtifactError(
                f"{stage} checkpoint counts must be non-negative integers."
            )
        checkpoint_errors = [dict(error) for error in errors]
        if any(
            not error
            or any(
                not isinstance(key, str)
                or not key
                or not isinstance(value, str)
                for key, value in error.items()
            )
            for error in checkpoint_errors
        ):
            raise PipelineArtifactError(
                f"{stage} checkpoint errors must be structured strings."
            )
        if set(inputs) != set(contract.inputs):
            raise PipelineArtifactError(
                f"{stage} input names do not match its contract."
            )
        self._verify_publish_preconditions(stage, inputs, contract)
        if set(outputs) != set(contract.outputs):
            raise PipelineArtifactError(
                f"{stage} output names do not match its contract."
            )

        expected_paths = self._expected_paths(stage)
        if set(expected_paths) != set(outputs):
            raise PipelineArtifactError(
                f"{stage} output path contract is incomplete."
            )
        output_artifacts: dict[str, PipelineArtifact] = {}
        for name, schema_version in contract.outputs.items():
            path = Path(outputs[name]).resolve()
            if path != expected_paths[name].resolve():
                raise PipelineArtifactError(
                    f"{stage} output {name} uses an unexpected path."
                )
            output_artifacts[name] = self._capture(
                name=name,
                path=path,
                schema_version=schema_version,
                producer_stage=stage,
            )
            self._verify_live_artifact(output_artifacts[name])

        manifest = self._load_manifest(required=False)
        if manifest is None:
            manifest = {
                "manifest_schema_version": MANIFEST_SCHEMA_VERSION,
                "dataset_identity": self.config.dataset_identity,
                "pipeline_fingerprint": self.config.pipeline_fingerprint,
                "artifacts": {},
                "stage_runs": {},
            }
        elif (
            manifest["dataset_identity"] != self.config.dataset_identity
            or manifest["pipeline_fingerprint"]
            != self.config.pipeline_fingerprint
        ):
            raise PipelineArtifactError(
                "Existing artifact manifest belongs to another dataset or "
                "pipeline configuration; refusing implicit fallback."
            )

        artifact_records: dict[str, PipelineArtifact] = {
            name: artifact
            for name, artifact in self._artifacts_from_manifest(
                manifest
            ).items()
        }
        for name, artifact in inputs.items():
            existing = artifact_records.get(name)
            if (
                existing is not None
                and existing.artifact_id != artifact.artifact_id
                and stage != "source_split"
            ):
                raise PipelineArtifactError(
                    f"Input artifact {name} changed after its registration."
                )
            artifact_records[name] = artifact

        output_ids = {
            name: artifact.artifact_id
            for name, artifact in output_artifacts.items()
        }
        input_ids = {
            name: artifact.artifact_id
            for name, artifact in inputs.items()
        }
        stage_run_id = self._stage_run_id(
            stage,
            input_ids,
            output_ids,
            self.config.fingerprint,
            outcome,
            checkpoint_counts,
            checkpoint_errors,
        )
        stage_runs = dict(manifest["stage_runs"])
        previous_run = stage_runs.get(stage)
        previous_inputs = (
            previous_run["inputs"] if previous_run is not None else {}
        )
        previous_outputs = (
            previous_run["outputs"] if previous_run is not None else {}
        )
        changed = (
            previous_inputs != input_ids
            or previous_outputs != output_ids
        )
        if changed:
            self._invalidate_downstream(
                stage,
                artifact_records,
                stage_runs,
            )

        for name, artifact in output_artifacts.items():
            artifact_records[name] = artifact
        stage_runs[stage] = {
            "run_id": stage_run_id,
            "stage": stage,
            "status": "COMPLETED",
            "outcome": outcome,
            "config_fingerprint": self.config.fingerprint,
            "inputs": input_ids,
            "outputs": output_ids,
            "counts": checkpoint_counts,
            "errors": checkpoint_errors,
        }
        self._write_manifest(
            {
                "manifest_schema_version": MANIFEST_SCHEMA_VERSION,
                "dataset_identity": self.config.dataset_identity,
                "pipeline_fingerprint": self.config.pipeline_fingerprint,
                "artifacts": {
                    name: artifact.to_dict()
                    for name, artifact in sorted(
                        artifact_records.items()
                    )
                },
                "stage_runs": stage_runs,
            }
        )
        return output_artifacts

    def _contract(self, stage: str) -> _StageContract:
        try:
            return _STAGE_CONTRACTS[stage]
        except KeyError as exc:
            raise PipelineArtifactError(
                f"Pipeline stage has no artifact contract: {stage!r}."
            ) from exc

    def _verify_publish_preconditions(
        self,
        stage: str,
        inputs: Mapping[str, PipelineArtifact],
        contract: _StageContract,
    ) -> None:
        manifest = self._load_manifest(required=stage != "source_split")
        artifacts = (
            self._artifacts_from_manifest(manifest)
            if manifest is not None
            else {}
        )
        stage_runs = manifest["stage_runs"] if manifest is not None else {}

        for predecessor in _STAGE_DEPENDENCIES[stage]:
            predecessor_run = stage_runs.get(predecessor)
            if (
                predecessor_run is None
                or predecessor_run["status"] != "COMPLETED"
                or predecessor_run["outcome"] == "FAILED"
            ):
                raise PipelineArtifactError(
                    f"{stage} requires a completed {predecessor} stage."
                )
            self._verify_stage_run_links(
                predecessor_run,
                artifacts,
                _STAGE_CONTRACTS[predecessor],
            )

        for name, requirement in contract.inputs.items():
            artifact = inputs[name]
            self._verify_artifact_contract(
                artifact,
                name=name,
                requirement=requirement,
            )
            self._verify_live_artifact(artifact)
            if artifact.dataset_identity != self.config.dataset_identity:
                raise PipelineArtifactError(
                    f"{stage} input {name} belongs to another dataset."
                )
            if (
                artifact.pipeline_fingerprint
                != self.config.pipeline_fingerprint
            ):
                raise PipelineArtifactError(
                    f"{stage} input {name} belongs to another pipeline "
                    "configuration."
                )
            registered = artifacts.get(name)
            if stage != "source_split" and (
                registered is None
                or registered.artifact_id != artifact.artifact_id
            ):
                raise PipelineArtifactError(
                    f"{stage} input {name} is not the currently registered "
                    "artifact."
                )

        if stage == "export":
            validation = self._read_json_artifact(inputs["validation_report"])
            if validation.get("status") != "PASS":
                raise PipelineArtifactError(
                    "Export requires a passing final validation report."
                )

    @staticmethod
    def _read_json_artifact(
        artifact: PipelineArtifact,
    ) -> dict[str, Any]:
        try:
            payload = json.loads(
                Path(artifact.path).read_text(encoding="utf-8")
            )
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise PipelineArtifactError(
                f"Cannot read JSON artifact {artifact.name}."
            ) from exc
        if not isinstance(payload, dict):
            raise PipelineArtifactError(
                f"JSON artifact {artifact.name} must be an object."
            )
        return payload

    def _expected_paths(self, stage: str) -> dict[str, Path]:
        if stage == "source_split":
            return {
                "source_splits": self.config.splits_path,
                "duplicate_groups": (
                    self.config.metadata_path.parent
                    / "duplicate_groups.csv"
                ),
                "split_report": (
                    self.config.output_path("reports_dir")
                    / "split_report.json"
                ),
            }
        if stage == "sample_loading":
            return {
                "sample_index": (
                    self.config.output_path("candidate_dir")
                    / "loaded_samples.json"
                ),
            }
        if stage == "variant_generation":
            return {
                "variant_sources": self.config.variants_root,
                "variant_registry": self.config.registry_path,
                "variant_report": self.config.report_path,
            }
        if stage == "pair_generation":
            return {
                "pair_candidates": (
                    self.config.output_path("candidate_dir")
                    / "pair_candidates.json"
                ),
                "pair_generation_report": (
                    self.config.output_path("reports_dir")
                    / "pair_generation_report.json"
                ),
            }
        if stage == "pair_assembly":
            return {
                "assembled_pairs": (
                    self.config.output_path("candidate_dir")
                    / "assembled_pairs.json"
                ),
                "assembly_report": (
                    self.config.output_path("reports_dir")
                    / "pair_assembly_report.json"
                ),
            }
        if stage == "selection":
            return {
                "selected_pairs": (
                    self.config.output_path("selected_dir")
                    / "selected_pairs.json"
                ),
                "selection_report": (
                    self.config.output_path("reports_dir")
                    / "selection_report.json"
                ),
            }
        if stage == "validation":
            return {
                "validation_report": (
                    self.config.output_path("reports_dir")
                    / "final_validation_report.json"
                ),
            }
        if stage == "export":
            return {
                "final_dataset": self.config.final_dataset_path,
            }
        if stage == "manifest":
            return {
                "pipeline_report": self.config.pipeline_report_path,
                "release_manifest": self.config.release_manifest_path,
            }
        raise PipelineArtifactError(
            f"Pipeline stage has no output path contract: {stage!r}."
        )

    def _capture(
        self,
        *,
        name: str,
        path: Path | str,
        schema_version: str,
        producer_stage: str,
    ) -> PipelineArtifact:
        resolved = self._resolve_regular_artifact_path(Path(path))
        kind = "directory" if resolved.is_dir() else "file"
        digest = self._hash_path(resolved, kind)
        record_data = {
            "name": name,
            "path": str(resolved),
            "sha256": digest,
            "schema_version": schema_version,
            "producer_stage": producer_stage,
            "dataset_identity": self.config.dataset_identity,
            "pipeline_fingerprint": self.config.pipeline_fingerprint,
            "kind": kind,
        }
        artifact_id = self._artifact_id(record_data)
        return PipelineArtifact(
            artifact_id=artifact_id,
            **record_data,
        )

    @staticmethod
    def _resolve_regular_artifact_path(path: Path) -> Path:
        if path.is_symlink():
            raise PipelineArtifactError(
                f"Symbolic-link artifacts are not supported: {path}"
            )
        try:
            resolved = path.resolve(strict=True)
        except OSError as exc:
            raise PipelineArtifactError(
                f"Required artifact does not exist: {path}"
            ) from exc
        if not resolved.is_file() and not resolved.is_dir():
            raise PipelineArtifactError(
                f"Artifact is not a regular file or directory: {path}"
            )
        return resolved

    @classmethod
    def _hash_path(cls, path: Path, kind: str) -> str:
        if kind == "file":
            digest = hashlib.sha256()
            try:
                with path.open("rb") as file:
                    for chunk in iter(
                        lambda: file.read(1024 * 1024),
                        b"",
                    ):
                        digest.update(chunk)
            except OSError as exc:
                raise PipelineArtifactError(
                    f"Cannot hash artifact: {path}"
                ) from exc
            return digest.hexdigest()

        if kind != "directory":
            raise PipelineArtifactError(
                f"Unsupported artifact kind: {kind!r}."
            )
        entries: list[tuple[str, str]] = []
        try:
            paths = sorted(
                path.rglob("*"),
                key=lambda item: item.relative_to(path).as_posix(),
            )
            for child in paths:
                if child.name == ".safepersist-writer.lock":
                    continue
                if child.is_symlink():
                    raise PipelineArtifactError(
                        f"Directory artifact contains a symbolic link: "
                        f"{child}"
                    )
                if child.is_dir():
                    continue
                if not child.is_file():
                    raise PipelineArtifactError(
                        f"Directory artifact contains a special file: "
                        f"{child}"
                    )
                entries.append(
                    (
                        child.relative_to(path).as_posix(),
                        cls._hash_path(child, "file"),
                    )
                )
        except OSError as exc:
            raise PipelineArtifactError(
                f"Cannot enumerate directory artifact: {path}"
            ) from exc
        payload = json.dumps(
            entries,
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def _verify_artifact_contract(
        self,
        artifact: PipelineArtifact,
        *,
        name: str,
        requirement: _ArtifactRequirement,
    ) -> None:
        if artifact.name != name:
            raise PipelineArtifactError(
                f"Expected artifact {name!r}, got {artifact.name!r}."
            )
        if artifact.producer_stage != requirement.producer_stage:
            raise PipelineArtifactError(
                f"Artifact {name} has wrong provenance: "
                f"{artifact.producer_stage!r}."
            )
        if artifact.schema_version not in requirement.schema_versions:
            raise PipelineArtifactError(
                f"Artifact {name} has incompatible schema "
                f"{artifact.schema_version!r}."
            )
        expected_path = self._expected_artifact_path(name)
        if Path(artifact.path) != expected_path.resolve():
            raise PipelineArtifactError(
                f"Artifact {name} is registered at an unexpected path."
            )
        if artifact.dataset_identity != self.config.dataset_identity:
            raise PipelineArtifactError(
                f"Artifact {name} belongs to another dataset."
            )
        if (
            artifact.pipeline_fingerprint
            != self.config.pipeline_fingerprint
        ):
            raise PipelineArtifactError(
                f"Artifact {name} belongs to another configuration."
            )

    def _expected_artifact_path(self, name: str) -> Path:
        all_paths: dict[str, Path] = {}
        for stage in _STAGE_CONTRACTS:
            all_paths.update(self._expected_paths(stage))
        all_paths["source_metadata"] = self.config.metadata_path
        try:
            return all_paths[name]
        except KeyError as exc:
            raise PipelineArtifactError(
                f"Artifact has no path contract: {name!r}."
            ) from exc

    def _verify_live_artifact(self, artifact: PipelineArtifact) -> None:
        path = self._resolve_regular_artifact_path(Path(artifact.path))
        kind = "directory" if path.is_dir() else "file"
        if kind != artifact.kind:
            raise PipelineArtifactError(
                f"Artifact kind changed after registration: {artifact.name}."
            )
        current_hash = self._hash_path(path, kind)
        if current_hash != artifact.sha256:
            raise PipelineArtifactError(
                f"Artifact SHA-256 mismatch: {artifact.name}."
            )
        self._validate_artifact_content(artifact)
        if self._artifact_id(
            {
                "name": artifact.name,
                "path": artifact.path,
                "sha256": artifact.sha256,
                "schema_version": artifact.schema_version,
                "producer_stage": artifact.producer_stage,
                "dataset_identity": artifact.dataset_identity,
                "pipeline_fingerprint": artifact.pipeline_fingerprint,
                "kind": artifact.kind,
            }
        ) != artifact.artifact_id:
            raise PipelineArtifactError(
                f"Artifact identity is inconsistent: {artifact.name}."
            )

    def _validate_artifact_content(
        self,
        artifact: PipelineArtifact,
    ) -> None:
        if artifact.kind == "directory":
            return
        path = Path(artifact.path)
        json_artifact_schemas = {
            "sample_index": (
                SAMPLE_INDEX_SCHEMA_VERSION,
                "samples",
            ),
            "pair_candidates": (
                PAIR_CANDIDATES_SCHEMA_VERSION,
                "pairs",
            ),
            "assembled_pairs": (
                ASSEMBLED_PAIRS_SCHEMA_VERSION,
                "pairs",
            ),
            "selected_pairs": (
                SELECTED_PAIRS_SCHEMA_VERSION,
                "pairs",
            ),
        }
        if artifact.name in json_artifact_schemas:
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                raise PipelineArtifactError(
                    f"Cannot read artifact {artifact.name}."
                ) from exc
            expected_schema, collection_name = json_artifact_schemas[
                artifact.name
            ]
            collection = (
                payload.get(collection_name)
                if isinstance(payload, dict)
                else None
            )
            if (
                not isinstance(payload, dict)
                or payload.get("schema_version") != expected_schema
                or artifact.schema_version != expected_schema
                or not isinstance(collection, list)
            ):
                raise PipelineArtifactError(
                    f"Artifact {artifact.name} has an incompatible JSON "
                    "schema."
                )
            return

        report_schema_versions = {
            "pair_generation_report": PAIR_GENERATION_REPORT_SCHEMA_VERSION,
            "assembly_report": ASSEMBLY_REPORT_SCHEMA_VERSION,
            "selection_report": SELECTION_REPORT_SCHEMA_VERSION,
            "validation_report": VALIDATION_REPORT_SCHEMA_VERSION,
            "pipeline_report": PIPELINE_REPORT_SCHEMA_VERSION,
            "release_manifest": RELEASE_MANIFEST_SCHEMA_VERSION,
        }
        if artifact.name in report_schema_versions:
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                raise PipelineArtifactError(
                    f"Cannot read artifact {artifact.name}."
                ) from exc
            if (
                not isinstance(payload, dict)
                or payload.get("schema_version")
                != report_schema_versions[artifact.name]
                or artifact.schema_version
                != report_schema_versions[artifact.name]
                or not isinstance(payload.get("status"), str)
            ):
                raise PipelineArtifactError(
                    f"Artifact {artifact.name} has an incompatible report "
                    "schema."
                )
            if artifact.name == "release_manifest" and payload[
                "status"
            ] not in {"READY", "FAILED", "PARTIAL"}:
                raise PipelineArtifactError(
                    "Release manifest has an invalid release state."
                )
            if artifact.name == "pipeline_report" and (
                payload["status"] not in {"SUCCESS", "FAILED", "PARTIAL"}
                or payload.get("release_state")
                not in {"READY", "FAILED", "PARTIAL"}
            ):
                raise PipelineArtifactError(
                    "Pipeline report has an invalid pipeline or release "
                    "state."
                )
            return

        if artifact.name == "final_dataset":
            expected_fields = (
                "pair_id",
                "sample_a_id",
                "sample_b_id",
                "label",
                "pair_type",
                "split",
                "language",
                "source_a_id",
                "source_b_id",
                "problem_a_id",
                "problem_b_id",
                "generation_method",
                "created_seed",
            )
            try:
                with path.open(
                    "r",
                    encoding="utf-8-sig",
                    newline="",
                ) as file:
                    reader = csv.DictReader(file)
                    if tuple(reader.fieldnames or ()) != expected_fields:
                        raise PipelineArtifactError(
                            "Final dataset has an incompatible CSV schema."
                        )
                    rows = list(reader)
            except (OSError, UnicodeError, csv.Error) as exc:
                raise PipelineArtifactError(
                    "Cannot read final dataset artifact."
                ) from exc
            if not rows:
                raise PipelineArtifactError(
                    "Final dataset artifact is empty."
                )
            return

        if artifact.name in {
            "source_splits",
            "duplicate_groups",
            "variant_registry",
        }:
            expected_fields = {
                "source_splits": _SOURCE_SPLIT_FIELDS,
                "duplicate_groups": _DUPLICATE_GROUP_FIELDS,
                "variant_registry": tuple(VARIANT_REGISTRY_COLUMNS),
            }[artifact.name]
            try:
                with path.open(
                    "r",
                    encoding="utf-8-sig",
                    newline="",
                ) as file:
                    reader = csv.DictReader(file)
                    if tuple(reader.fieldnames or ()) != expected_fields:
                        raise PipelineArtifactError(
                            f"Artifact {artifact.name} has an "
                            "incompatible CSV schema."
                        )
                    rows = list(reader)
            except (OSError, UnicodeError, csv.Error) as exc:
                raise PipelineArtifactError(
                    f"Cannot read artifact {artifact.name}."
                ) from exc

            if artifact.name == "source_splits":
                if not rows:
                    raise PipelineArtifactError(
                        "Source-split artifact has no assignments."
                    )
                seen_sample_ids: set[str] = set()
                for row in rows:
                    if (
                        not row["sample_id"]
                        or not row["problem_id"]
                        or row["split"]
                        not in {"train", "validation", "test"}
                        or not _is_sha256(row["content_sha256"])
                        or row["sample_id"] in seen_sample_ids
                    ):
                        raise PipelineArtifactError(
                            "Source-split artifact contains an invalid "
                            "or duplicate row."
                        )
                    seen_sample_ids.add(row["sample_id"])
            elif artifact.name == "duplicate_groups":
                seen_group_ids: set[str] = set()
                for row in rows:
                    try:
                        sample_ids = json.loads(row["sample_ids"])
                        sample_count = int(row["sample_count"])
                    except (TypeError, ValueError, json.JSONDecodeError) as exc:
                        raise PipelineArtifactError(
                            "Duplicate-group artifact contains an invalid "
                            "row."
                        ) from exc
                    if (
                        not row["duplicate_group_id"]
                        or row["duplicate_group_id"] in seen_group_ids
                        or not _is_sha256(row["content_sha256"])
                        or sample_count <= 0
                        or not isinstance(sample_ids, list)
                        or len(sample_ids) != sample_count
                        or any(
                            not isinstance(sample_id, str)
                            or not sample_id
                            for sample_id in sample_ids
                        )
                    ):
                        raise PipelineArtifactError(
                            "Duplicate-group artifact contains an invalid "
                            "or duplicate row."
                        )
                    seen_group_ids.add(row["duplicate_group_id"])
            else:
                seen_variant_ids: set[str] = set()
                for row in rows:
                    if (
                        not row["variant_id"]
                        or row["variant_id"] in seen_variant_ids
                        or not row["original_sample_id"]
                        or not row["problem_id"]
                        or row["split"]
                        not in {"train", "validation", "test"}
                        or row["validation_status"] != "PASS"
                        or not _is_sha256(row["source_hash"])
                        or any(
                            not row[field]
                            for field in (
                                "variant_index",
                                "transformation_type",
                                "generation_seed",
                                "validator_version",
                                "source_path",
                                "original_source_path",
                                "created_at",
                            )
                        )
                    ):
                        raise PipelineArtifactError(
                            "Variant-registry artifact contains an invalid "
                            "or duplicate row."
                        )
                    seen_variant_ids.add(row["variant_id"])
            return

        if artifact.name in {"split_report", "variant_report"}:
            try:
                report = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, json.JSONDecodeError) as exc:
                raise PipelineArtifactError(
                    f"Cannot read artifact {artifact.name}."
                ) from exc
            allowed_statuses = (
                {"completed"}
                if artifact.name == "split_report"
                else {"SUCCESS", "PARTIAL"}
            )
            if not isinstance(report, dict) or report.get(
                "status"
            ) not in allowed_statuses:
                raise PipelineArtifactError(
                    f"Artifact {artifact.name} has an invalid report "
                    "schema or status."
                )

    @staticmethod
    def _artifact_id(record: Mapping[str, str]) -> str:
        payload = json.dumps(
            dict(record),
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    @staticmethod
    def _stage_run_id(
        stage: str,
        inputs: Mapping[str, str],
        outputs: Mapping[str, str],
        config_fingerprint: str,
        outcome: str,
        counts: Mapping[str, int],
        errors: list[Mapping[str, str]],
    ) -> str:
        payload = json.dumps(
            {
                "stage": stage,
                "inputs": dict(sorted(inputs.items())),
                "outputs": dict(sorted(outputs.items())),
                "config_fingerprint": config_fingerprint,
                "outcome": outcome,
                "counts": dict(sorted(counts.items())),
                "errors": errors,
            },
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def _load_manifest(self, *, required: bool) -> dict[str, Any] | None:
        if self.manifest_path.is_symlink():
            raise PipelineArtifactError(
                "Pipeline artifact manifest must not be a symbolic link."
            )
        if not self.manifest_path.exists():
            if required:
                raise PipelineArtifactError(
                    "Pipeline artifact manifest is missing; run the "
                    "declared predecessor stage first."
                )
            return None
        if not self.manifest_path.is_file():
            raise PipelineArtifactError(
                "Pipeline artifact manifest is not a regular file."
            )
        try:
            manifest = json.loads(
                self.manifest_path.read_text(encoding="utf-8")
            )
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise PipelineArtifactError(
                "Pipeline artifact manifest is corrupt or unreadable."
            ) from exc
        if not isinstance(manifest, dict) or set(manifest) != _MANIFEST_FIELDS:
            raise PipelineArtifactError(
                "Pipeline artifact manifest has an invalid schema."
            )
        if any(
            not isinstance(manifest[field], str) or not manifest[field]
            for field in (
                "manifest_schema_version",
                "dataset_identity",
                "pipeline_fingerprint",
            )
        ):
            raise PipelineArtifactError(
                "Pipeline artifact manifest identity fields are invalid."
            )
        if manifest["manifest_schema_version"] != MANIFEST_SCHEMA_VERSION:
            raise PipelineArtifactError(
                "Pipeline artifact manifest schema is incompatible."
            )
        if not isinstance(manifest["artifacts"], dict) or not isinstance(
            manifest["stage_runs"], dict
        ):
            raise PipelineArtifactError(
                "Pipeline artifact manifest collections are invalid."
            )
        if (
            manifest["dataset_identity"] != self.config.dataset_identity
            or manifest["pipeline_fingerprint"]
            != self.config.pipeline_fingerprint
        ):
            raise PipelineArtifactError(
                "Pipeline artifact manifest belongs to another dataset or "
                "configuration."
            )
        self._artifacts_from_manifest(manifest)
        self._validate_stage_runs(manifest)
        return manifest

    def _artifacts_from_manifest(
        self,
        manifest: Mapping[str, Any],
    ) -> dict[str, PipelineArtifact]:
        records: dict[str, PipelineArtifact] = {}
        for name, value in manifest["artifacts"].items():
            if (
                not isinstance(name, str)
                or not isinstance(value, dict)
                or set(value) != _RECORD_FIELDS
            ):
                raise PipelineArtifactError(
                    "Pipeline artifact manifest contains an invalid record."
                )
            if value["name"] != name:
                raise PipelineArtifactError(
                    "Artifact key and record name do not match."
                )
            if any(
                not isinstance(value[field], str) or not value[field]
                for field in _RECORD_FIELDS
            ):
                raise PipelineArtifactError(
                    f"Artifact {name} has invalid fields."
                )
            digest = value["sha256"]
            if not isinstance(digest, str) or not _SHA256_PATTERN.fullmatch(
                digest
            ):
                raise PipelineArtifactError(
                    f"Artifact {name} has an invalid SHA-256."
                )
            artifact = PipelineArtifact(**value)
            if (
                artifact.kind not in {"file", "directory"}
                or not Path(artifact.path).is_absolute()
                or artifact.dataset_identity
                != manifest["dataset_identity"]
                or artifact.pipeline_fingerprint
                != manifest["pipeline_fingerprint"]
            ):
                raise PipelineArtifactError(
                    f"Artifact {name} has incompatible identity metadata."
                )
            if artifact.artifact_id != self._artifact_id(
                {
                    "name": artifact.name,
                    "path": artifact.path,
                    "sha256": artifact.sha256,
                    "schema_version": artifact.schema_version,
                    "producer_stage": artifact.producer_stage,
                    "dataset_identity": artifact.dataset_identity,
                    "pipeline_fingerprint": (
                        artifact.pipeline_fingerprint
                    ),
                    "kind": artifact.kind,
                }
            ):
                raise PipelineArtifactError(
                    f"Artifact identity is inconsistent: {name}."
                )
            records[name] = artifact
        return records

    def _validate_stage_runs(self, manifest: Mapping[str, Any]) -> None:
        for stage, record in manifest["stage_runs"].items():
            if (
                stage not in _STAGE_CONTRACTS
                or not isinstance(record, dict)
                or set(record) != _STAGE_RUN_FIELDS
            ):
                raise PipelineArtifactError(
                    "Pipeline artifact manifest contains an invalid stage "
                    "record."
                )
            if (
                record["stage"] != stage
                or record["status"] != "COMPLETED"
                or not isinstance(record["outcome"], str)
                or record["outcome"] not in {
                    "SUCCESS",
                    "PARTIAL",
                    "FAILED",
                }
                or not isinstance(record["run_id"], str)
                or not _SHA256_PATTERN.fullmatch(record["run_id"])
                or not isinstance(record["config_fingerprint"], str)
                or not record["config_fingerprint"]
                or not isinstance(record["inputs"], dict)
                or not isinstance(record["outputs"], dict)
                or not isinstance(record["counts"], dict)
                or any(
                    not isinstance(name, str)
                    or not name
                    or type(count) is not int
                    or count < 0
                    for name, count in record["counts"].items()
                )
                or not isinstance(record["errors"], list)
                or any(
                    not isinstance(error, dict)
                    or not error
                    or any(
                        not isinstance(key, str)
                        or not key
                        or not isinstance(value, str)
                        for key, value in error.items()
                    )
                    for error in record["errors"]
                )
                or any(
                    not isinstance(name, str)
                    or not isinstance(artifact_id, str)
                    or not artifact_id
                    for values in (
                        record["inputs"],
                        record["outputs"],
                    )
                    for name, artifact_id in values.items()
                )
            ):
                raise PipelineArtifactError(
                    f"Invalid stage state recorded for {stage}."
                )
            expected_run_id = self._stage_run_id(
                stage,
                record["inputs"],
                record["outputs"],
                record["config_fingerprint"],
                record["outcome"],
                record["counts"],
                record["errors"],
            )
            if record["run_id"] != expected_run_id:
                raise PipelineArtifactError(
                    f"Stage identity is inconsistent for {stage}."
                )

    def _verify_stage_run_links(
        self,
        stage_run: Mapping[str, Any],
        artifacts: Mapping[str, PipelineArtifact],
        contract: _StageContract,
    ) -> None:
        if (
            set(stage_run["inputs"]) != set(contract.inputs)
            or set(stage_run["outputs"]) != set(contract.outputs)
        ):
            raise PipelineArtifactError(
                f"{stage_run['stage']} stage record violates its contract."
            )
        for name, artifact_id in stage_run["inputs"].items():
            artifact = artifacts.get(name)
            if artifact is None or artifact.artifact_id != artifact_id:
                raise PipelineArtifactError(
                    f"{stage_run['stage']} references a missing or stale "
                    f"input artifact: {name}."
                )
            self._verify_artifact_contract(
                artifact,
                name=name,
                requirement=contract.inputs[name],
            )
        for name, artifact_id in stage_run["outputs"].items():
            artifact = artifacts.get(name)
            if artifact is None or artifact.artifact_id != artifact_id:
                raise PipelineArtifactError(
                    f"{stage_run['stage']} references a missing or stale "
                    f"output artifact: {name}."
                )
            expected_schema = contract.outputs[name]
            if (
                artifact.producer_stage != stage_run["stage"]
                or artifact.schema_version != expected_schema
                or artifact.path
                != str(self._expected_artifact_path(name).resolve())
            ):
                raise PipelineArtifactError(
                    f"{stage_run['stage']} output provenance or schema is "
                    f"invalid for {name}."
                )
            self._verify_live_artifact(artifact)

    def _verify_existing_outputs(
        self,
        stage: str,
        stage_run: Mapping[str, Any],
        artifacts: Mapping[str, PipelineArtifact],
    ) -> None:
        for name in _STAGE_CONTRACTS[stage].outputs:
            artifact = artifacts.get(name)
            if artifact is None:
                raise PipelineArtifactError(
                    f"Existing stage output is not registered: {name}."
                )
            self._verify_live_artifact(artifact)

    def _reject_untracked_existing_outputs(
        self,
        stage: str,
    ) -> None:
        for name in _STAGE_CONTRACTS[stage].outputs:
            path = self._expected_artifact_path(name)
            if path.exists():
                raise PipelineArtifactError(
                    f"Unverified pre-existing output blocks {stage}: {path}"
                )

    def _invalidate_downstream(
        self,
        stage: str,
        artifacts: dict[str, PipelineArtifact],
        stage_runs: dict[str, Any],
    ) -> None:
        pending = list(_DOWNSTREAM_STAGES[stage])
        while pending:
            downstream = pending.pop()
            stage_runs.pop(downstream, None)
            for artifact_name, artifact in tuple(artifacts.items()):
                if artifact.producer_stage == downstream:
                    artifacts.pop(artifact_name, None)
            pending.extend(_DOWNSTREAM_STAGES[downstream])

    def _write_manifest(self, manifest: Mapping[str, Any]) -> None:
        self.manifest_path.parent.mkdir(parents=True, exist_ok=True)
        payload = (
            json.dumps(
                manifest,
                ensure_ascii=False,
                allow_nan=False,
                indent=2,
                sort_keys=True,
            )
            + "\n"
        ).encode("utf-8")
        result = SafePersistence.persist_bytes(
            destination=self.manifest_path.absolute(),
            payload=payload,
            authorized_root=self.manifest_path.parent.resolve(),
            collision_mode=CollisionMode.REPLACE,
        )
        if result.status not in (
            PersistenceStatus.COMMITTED,
            PersistenceStatus.COMMITTED_WITH_WARNINGS,
        ):
            raise PipelineArtifactError(
                result.primary_error
                or (
                    "Pipeline artifact manifest persistence was not "
                    f"durably committed: {result.status.value}"
                )
            )
        try:
            committed_payload = self.manifest_path.read_bytes()
        except OSError as exc:
            raise PipelineArtifactError(
                "Pipeline artifact manifest could not be read after commit."
            ) from exc
        if committed_payload != payload:
            raise PipelineArtifactError(
                "Pipeline artifact manifest differs from the committed "
                "payload."
            )

