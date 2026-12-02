import json
from dataclasses import replace

import pytest

from pipeline_test_support import (
    create_pipeline_config,
    create_variant_outputs,
    publish_sample_loading,
    publish_source_split,
)
from src.data.pipeline_artifacts import (
    PipelineArtifactError,
    PipelineArtifactStore,
)
from src.data.unified_pipeline_config import UnifiedPipelineConfig


def test_missing_predecessor_manifest_fails_closed(tmp_path):
    config = create_pipeline_config(tmp_path)
    store = PipelineArtifactStore(config)

    with pytest.raises(PipelineArtifactError, match="manifest is missing"):
        store.verify_stage_inputs("variant_generation")


def test_missing_source_split_output_fails_before_variant_stage(tmp_path):
    config = create_pipeline_config(tmp_path)
    publish_source_split(config)
    store = publish_sample_loading(config)
    config.splits_path.unlink()

    with pytest.raises(PipelineArtifactError, match="does not exist"):
        store.verify_stage_inputs("sample_loading")


def test_mutated_source_metadata_is_rejected_as_stale(tmp_path):
    config = create_pipeline_config(tmp_path)
    publish_source_split(config)
    store = publish_sample_loading(config)
    with config.metadata_path.open("a", encoding="utf-8") as file:
        file.write("# changed\n")

    with pytest.raises(PipelineArtifactError, match="SHA-256 mismatch"):
        store.verify_stage_inputs("sample_loading")


def test_wrong_stage_provenance_is_rejected(tmp_path):
    config = create_pipeline_config(tmp_path)
    store = PipelineArtifactStore(config)
    input_artifact = replace(
        store.capture_source_metadata(),
        producer_stage="untrusted_stage",
    )

    with pytest.raises(PipelineArtifactError, match="wrong provenance"):
        store._verify_artifact_contract(
            input_artifact,
            name="source_metadata",
            requirement=store._contract("source_split").inputs[
                "source_metadata"
            ],
        )


def test_incompatible_artifact_schema_is_rejected(tmp_path):
    config = create_pipeline_config(tmp_path)
    store = publish_source_split(config)
    split_artifact = store.verify_stage_inputs(
        "sample_loading"
    )["source_splits"]
    incompatible = replace(
        split_artifact,
        schema_version="source-splits/99.0.0",
    )

    with pytest.raises(PipelineArtifactError, match="incompatible schema"):
        store._verify_artifact_contract(
            incompatible,
            name="source_splits",
            requirement=store._contract("sample_loading").inputs[
                "source_splits"
            ],
        )


def test_variant_stage_output_tree_is_hash_verified(tmp_path):
    config = create_pipeline_config(tmp_path)
    publish_source_split(config)
    store = publish_sample_loading(config)
    inputs = store.verify_stage_inputs("variant_generation")
    outputs = store.expected_output_paths("variant_generation")
    create_variant_outputs(config)
    outputs["variant_report"].parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    outputs["variant_report"].write_text(
        '{"status":"SUCCESS"}\n',
        encoding="utf-8",
    )
    store.publish_stage(
        stage="variant_generation",
        inputs=inputs,
        outputs=outputs,
    )

    (outputs["variant_sources"] / "variant.cpp").write_text(
        "int main() { return 1; }\n",
        encoding="utf-8",
    )
    with pytest.raises(PipelineArtifactError, match="SHA-256 mismatch"):
        store.verify_stage_inputs("variant_generation")


def test_source_split_publication_rejects_incompatible_output_schema(
    tmp_path,
):
    config = create_pipeline_config(tmp_path)
    store = PipelineArtifactStore(config)
    source_metadata = store.prepare_source_split()
    outputs = store.expected_output_paths("source_split")
    outputs["source_splits"].parent.mkdir(parents=True, exist_ok=True)
    outputs["source_splits"].write_text(
        "sample_id,split\nsample-1,train\n",
        encoding="utf-8",
    )
    outputs["duplicate_groups"].write_text(
        "duplicate_group_id,content_sha256,sample_count,sample_ids\n",
        encoding="utf-8",
    )
    outputs["split_report"].parent.mkdir(parents=True, exist_ok=True)
    outputs["split_report"].write_text(
        '{"status":"completed"}\n',
        encoding="utf-8",
    )

    with pytest.raises(
        PipelineArtifactError,
        match="incompatible CSV schema",
    ):
        store.publish_stage(
            stage="source_split",
            inputs={"source_metadata": source_metadata},
            outputs=outputs,
        )


def test_malformed_stage_run_fails_closed(tmp_path):
    config = create_pipeline_config(tmp_path)
    publish_source_split(config)
    manifest_path = config.pipeline_manifest_path
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["stage_runs"]["source_split"]["inputs"] = ["source_metadata"]
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

    with pytest.raises(PipelineArtifactError, match="Invalid stage state"):
        PipelineArtifactStore(config).verify_stage_inputs(
            "variant_generation"
        )


def test_changed_predecessor_invalidates_downstream_without_deleting_files(
    tmp_path,
):
    config = create_pipeline_config(tmp_path)
    publish_source_split(config)
    store = publish_sample_loading(config)
    variant_inputs = store.verify_stage_inputs("variant_generation")
    outputs = store.expected_output_paths("variant_generation")
    create_variant_outputs(config)
    outputs["variant_report"].parent.mkdir(parents=True, exist_ok=True)
    outputs["variant_report"].write_text(
        '{"status":"SUCCESS"}\n',
        encoding="utf-8",
    )
    store.publish_stage(
        stage="variant_generation",
        inputs=variant_inputs,
        outputs=outputs,
    )

    metadata = config.metadata_path.read_text(encoding="utf-8")
    config.metadata_path.write_text(
        metadata.replace("sample.cpp", "renamed.cpp"),
        encoding="utf-8",
    )
    publish_source_split(config)

    manifest = json.loads(
        config.pipeline_manifest_path.read_text(encoding="utf-8")
    )
    assert "variant_generation" not in manifest["stage_runs"]
    assert outputs["variant_sources"].exists()
    with pytest.raises(
        PipelineArtifactError,
        match="requires a completed sample_loading",
    ):
        store.verify_stage_inputs("variant_generation")


def test_config_identity_mismatch_is_rejected(tmp_path):
    config = create_pipeline_config(tmp_path)
    publish_source_split(config)
    changed_data = config.raw
    changed_data["reproducibility"]["seed"] += 1
    changed_path = tmp_path / "config" / "changed.json"
    changed_path.write_text(json.dumps(changed_data), encoding="utf-8")
    changed = UnifiedPipelineConfig.load(changed_path)

    with pytest.raises(PipelineArtifactError, match="another dataset"):
        PipelineArtifactStore(changed).verify_stage_inputs(
            "variant_generation"
        )
