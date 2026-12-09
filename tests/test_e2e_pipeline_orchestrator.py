import csv
import json
from types import SimpleNamespace
from datetime import datetime, timezone

from pipeline_test_support import create_pipeline_config
from src.data.e2e_pipeline_orchestrator import E2EPipelineOrchestrator
from scripts.generate_source_splits import run_source_split
from src.data.final_dataset_validation_models import (
    FinalDatasetValidationReport,
    FinalDatasetValidationStatus,
)
from src.data.pipeline_artifacts import PipelineArtifactStore
from src.data.variant_generation_runner import VariantGenerationBatchResult
from src.data.variant_registry import (
    VariantRegistry,
    VariantRegistryRecord,
)
from src.safety.persistence_temp import (
    DirectorySyncResult,
    DirectorySyncState,
)


def _enable_directory_sync(monkeypatch):
    monkeypatch.setattr(
        "src.safety.safe_persistence.sync_committed_directory",
        lambda _path: DirectorySyncResult(DirectorySyncState.SYNCED),
    )


def _create_e2e_fixture(tmp_path):
    config = create_pipeline_config(tmp_path)
    source_root = config.source_root
    metadata_rows = []
    for index in range(6):
        sample_id = f"sample-{index}"
        source_path = source_root / "sources" / f"{sample_id}.cpp"
        source_path.parent.mkdir(parents=True, exist_ok=True)
        source = (
            f"int compute_{index}(int left, int right) "
            f"{{ return left + right + {index}; }}\n"
        )
        source_path.write_text(source, encoding="utf-8")
        metadata_rows.append(
            {
                "sample_id": sample_id,
                "problem_id": f"problem-{index}",
                "filename": source_path.name,
                "language": "CPP",
                "source_path": source_path.relative_to(
                    source_root
                ).as_posix(),
                "file_size_bytes": len(source.encode("utf-8")),
                "status": "success",
                "source_id": f"lineage-{index}",
                "original_sample_id": "",
            }
        )
    c_sample_path = source_root / "sources" / "c-sample.c"
    c_sample_path.write_text(
        "int c_value(void) { return 7; }\n",
        encoding="utf-8",
    )
    metadata_rows.append(
        {
            "sample_id": "c-sample",
            "problem_id": "c-problem",
            "filename": c_sample_path.name,
            "language": "C",
            "source_path": c_sample_path.relative_to(
                source_root
            ).as_posix(),
            "file_size_bytes": c_sample_path.stat().st_size,
            "status": "success",
            "source_id": "c-lineage",
            "original_sample_id": "",
        }
    )
    with config.metadata_path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(file, fieldnames=tuple(metadata_rows[0]))
        writer.writeheader()
        writer.writerows(metadata_rows)
    return config


class _FixtureVariantRunner:
    def __init__(self, config, *, partial=False):
        self.config = config
        self.partial = partial

    def run(self, samples):
        registry = VariantRegistry(self.config.registry_path)
        self.config.variants_root.mkdir(parents=True, exist_ok=True)
        for index, sample in enumerate(samples):
            variant_id = f"{sample.sample_id}_v001"
            variant_path = self.config.variants_root / f"{variant_id}.cpp"
            variant_source = sample.source_text + "\n"
            variant_path.write_text(variant_source, encoding="utf-8")
            record = VariantRegistryRecord(
                variant_id=variant_id,
                original_sample_id=sample.sample_id,
                problem_id=sample.problem_id,
                split=sample.split,
                variant_index=1,
                transformation_type="whitespace",
                generation_seed=index,
                validator_version="fixture",
                validation_status="PASS",
                source_path=str(variant_path),
                original_source_path=str(sample.source_path),
                source_hash=VariantRegistry.compute_sha256(variant_path),
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            registry.register(record)
        return VariantGenerationBatchResult(
            master_seed=self.config.random_seed,
            samples_processed=len(samples),
            samples_succeeded=len(samples) - int(self.partial),
            samples_partial=int(self.partial),
            variants_written=len(samples),
            variants_registered=len(samples),
        )


def _orchestrator(config, *, partial=False, source_split_runner=None):
    return E2EPipelineOrchestrator(
        config,
        source_split_runner=source_split_runner or run_source_split,
        variant_runner_factory=lambda pipeline_config: (
            _FixtureVariantRunner(pipeline_config, partial=partial)
        ),
    )


def test_e2e_pipeline_runs_all_stages_and_exports_verified_data(
    tmp_path,
    monkeypatch,
):
    _enable_directory_sync(monkeypatch)
    config = _create_e2e_fixture(tmp_path)

    result = _orchestrator(config).run()

    assert result.status == "SUCCESS", result.errors
    assert result.release_state == "READY"
    assert [stage.stage for stage in result.stages] == [
        "source_split",
        "sample_loading",
        "variant_generation",
        "pair_generation",
        "pair_assembly",
        "selection",
        "validation",
        "export",
        "manifest",
    ]
    assert all(stage.status == "SUCCESS" for stage in result.stages)
    assert result.stages[1].counts["samples_loaded"] == 6
    assert config.final_dataset_path.is_file()
    assert config.release_manifest_path.is_file()
    PipelineArtifactStore(config).verify_stage_inputs("manifest")
    report = json.loads(config.pipeline_report_path.read_text(encoding="utf-8"))
    assert report["status"] == result.status
    assert report["release_state"] == "READY"
    assert [stage["stage"] for stage in report["stages"]] == [
        stage.stage for stage in result.stages
    ]
    for stage in report["stages"]:
        assert stage["duration_ms"] >= 0
        if stage["stage"] == "manifest":
            assert all(
                "path" in output and "schema_version" in output
                for output in stage["outputs"]
            )
        else:
            assert all(
                output["artifact_id"] and output["sha256"]
                for output in stage["outputs"]
            )
    release = json.loads(
        config.release_manifest_path.read_text(encoding="utf-8")
    )
    assert release["status"] == "READY"
    assert release["dataset_schema_version"]
    assert release["random_seed"] == config.random_seed
    assert release["validation_fingerprint"]
    assert release["input_hashes"]
    assert release["output_hashes"]
    assert release["artifact_references"]
    assert release["final_counts"]["pairs"] == release["stage_counts"][
        "selection"
    ]["selected_pairs"]
    assert release["stage_counts"]["manifest"]["release_artifacts"] == 1


def test_e2e_pipeline_propagates_partial_variant_results(
    tmp_path,
    monkeypatch,
):
    _enable_directory_sync(monkeypatch)
    config = _create_e2e_fixture(tmp_path)

    result = _orchestrator(config, partial=True).run()

    assert result.status == "PARTIAL", result.errors
    assert result.stages[2].status == "PARTIAL"
    assert result.stages[-1].status == "PARTIAL"
    release = json.loads(
        config.release_manifest_path.read_text(encoding="utf-8")
    )
    assert release["status"] == "PARTIAL"
    assert result.release_state == "PARTIAL"


def test_required_stage_failure_stops_downstream_and_reports_failure(
    tmp_path,
):
    config = _create_e2e_fixture(tmp_path)

    def fail_source_split(_config):
        raise OSError("fixture split failure")

    result = _orchestrator(
        config,
        source_split_runner=fail_source_split,
    ).run()

    assert result.status == "FAILED"
    assert [stage.stage for stage in result.stages] == ["source_split"]
    assert not config.final_dataset_path.exists()
    assert result.report_path.is_file(), result.errors
    report = json.loads(result.report_path.read_text(encoding="utf-8"))
    assert report["status"] == "FAILED"
    assert report["release_state"] == "FAILED"
    assert report["errors"][0]["error_type"] == "OSError"


def test_restart_resumes_verified_checkpoints_without_rerunning_writers(
    tmp_path,
    monkeypatch,
):
    _enable_directory_sync(monkeypatch)
    config = _create_e2e_fixture(tmp_path)
    first = _orchestrator(config).run()
    assert first.release_state == "READY", first.errors
    release_before = config.release_manifest_path.read_bytes()

    def unexpected_source_split(_config):
        raise AssertionError("completed source split must be resumed")

    def unexpected_variant_runner(**_kwargs):
        raise AssertionError("completed variant stage must be resumed")

    resumed = E2EPipelineOrchestrator(
        config,
        source_split_runner=unexpected_source_split,
        variant_runner_factory=unexpected_variant_runner,
    ).run()

    assert resumed.status == "SUCCESS", resumed.errors
    assert resumed.release_state == "READY"
    assert resumed.run_id == first.run_id
    assert all(stage.resumed for stage in resumed.stages)
    assert config.release_manifest_path.read_bytes() == release_before


def test_corrupt_checkpoint_fails_before_any_stage_writer(tmp_path, monkeypatch):
    _enable_directory_sync(monkeypatch)
    config = _create_e2e_fixture(tmp_path)
    _orchestrator(config).run()
    manifest = json.loads(config.pipeline_manifest_path.read_text())
    manifest["stage_runs"]["selection"]["counts"]["selected_pairs"] += 1
    config.pipeline_manifest_path.write_text(json.dumps(manifest))

    def unexpected_source_split(_config):
        raise AssertionError("corrupt checkpoint must fail before writers")

    result = _orchestrator(
        config,
        source_split_runner=unexpected_source_split,
    ).run()

    assert result.status == "FAILED"
    assert result.release_state == "FAILED"
    assert result.stages[0].stage == "source_split"
    assert result.stages[0].status == "FAILED"
    assert "identity is inconsistent" in result.stages[0].error["message"]


def test_missing_checkpoint_artifact_is_not_recreated_on_restart(
    tmp_path,
    monkeypatch,
):
    _enable_directory_sync(monkeypatch)
    config = _create_e2e_fixture(tmp_path)
    _orchestrator(config).run()
    selected_pairs = config.output_path("selected_dir") / "selected_pairs.json"
    selected_pairs.unlink()
    final_before = config.final_dataset_path.read_bytes()

    def unexpected_source_split(_config):
        raise AssertionError("restart must not rerun source splitting")

    result = _orchestrator(
        config,
        source_split_runner=unexpected_source_split,
    ).run()

    assert result.status == "FAILED"
    assert result.release_state == "FAILED"
    assert result.stages[-1].stage == "selection"
    assert result.stages[-1].status == "FAILED"
    assert not selected_pairs.exists()
    assert config.final_dataset_path.read_bytes() == final_before


def test_mutated_release_manifest_is_rejected_on_restart(
    tmp_path,
    monkeypatch,
):
    _enable_directory_sync(monkeypatch)
    config = _create_e2e_fixture(tmp_path)
    _orchestrator(config).run()
    release = json.loads(config.release_manifest_path.read_text())
    release["random_seed"] += 1
    config.release_manifest_path.write_text(json.dumps(release))
    mutated_bytes = config.release_manifest_path.read_bytes()

    result = _orchestrator(config).run()

    assert result.status == "FAILED"
    assert result.release_state == "FAILED"
    assert result.stages[-1].stage == "manifest"
    assert result.stages[-1].status == "FAILED"
    assert config.release_manifest_path.read_bytes() == mutated_bytes


def test_unresolved_persistence_recovery_blocks_all_pipeline_writers(
    tmp_path,
    monkeypatch,
):
    config = _create_e2e_fixture(tmp_path)
    unresolved_path = tmp_path / "unresolved-temp"
    report = SimpleNamespace(
        directory=tmp_path,
        succeeded=True,
        transactions=(),
        orphan_files=(unresolved_path,),
        cleanup_outcomes=(),
        unresolved=(unresolved_path,),
        error=None,
    )
    monkeypatch.setattr(
        PipelineArtifactStore,
        "recover_persistence_transactions",
        lambda _self: (report,),
    )

    def unexpected_source_split(_config):
        raise AssertionError("unresolved persistence must stop the pipeline")

    result = _orchestrator(
        config,
        source_split_runner=unexpected_source_split,
    ).run()

    assert result.status == "FAILED"
    assert result.release_state == "FAILED"
    assert result.stages == ()
    assert result.errors[0]["stage"] == "recovery"
    assert not config.final_dataset_path.exists()
    assert not result.report_path.exists()


def test_persistence_recovery_precedes_source_stage_writer(tmp_path, monkeypatch):
    _enable_directory_sync(monkeypatch)
    config = _create_e2e_fixture(tmp_path)
    events = []
    recover = PipelineArtifactStore.recover_persistence_transactions

    def record_recovery(store):
        events.append("recovery")
        return recover(store)

    def source_split(pipeline_config):
        events.append("source_split")
        return run_source_split(pipeline_config)

    monkeypatch.setattr(
        PipelineArtifactStore,
        "recover_persistence_transactions",
        record_recovery,
    )
    result = _orchestrator(
        config,
        source_split_runner=source_split,
    ).run()

    assert events[:2] == ["recovery", "source_split"]
    assert result.release_state == "READY", result.errors


def test_validation_failure_cannot_be_bypassed_for_export(tmp_path, monkeypatch):
    config = _create_e2e_fixture(tmp_path)

    class RejectingValidator:
        def __init__(self, _config):
            pass

        def validate(
            self,
            pairs,
            _selection,
            *,
            canonical_metadata,
            config_fingerprint,
        ):
            pair_list = tuple(pairs)
            return FinalDatasetValidationReport(
                status=FinalDatasetValidationStatus.FAIL,
                total_pairs=len(pair_list),
                positive_count=sum(pair.label == 1 for pair in pair_list),
                negative_count=sum(pair.label == 0 for pair in pair_list),
                issues=(),
            )

    monkeypatch.setattr(
        "src.data.e2e_pipeline_orchestrator.FinalDatasetValidator",
        RejectingValidator,
    )
    result = _orchestrator(config).run()

    assert result.status == "FAILED"
    assert result.stages[-1].stage == "validation"
    assert result.stages[-1].status == "FAILED"
    assert not config.final_dataset_path.exists()
    assert all(stage.stage != "export" for stage in result.stages)
