import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from src.data.pipeline_artifacts import PipelineArtifactStore
from src.data.pipeline_stage_io import persist_verified_json
from src.data.unified_pipeline_config import UnifiedPipelineConfig


ROOT = Path(__file__).resolve().parents[1]
BASE_CONFIG_PATH = ROOT / "config" / "pair_generation_config.json"


def create_pipeline_config(tmp_path, *, language="CPP"):
    data = json.loads(BASE_CONFIG_PATH.read_text(encoding="utf-8"))
    dataset_root = tmp_path / "dataset"
    metadata_dir = dataset_root / "metadata"
    output_root = tmp_path / "pipeline-output"
    reports_dir = output_root / "reports"

    data["dataset"].update(
        language=language,
        root=str(dataset_root),
        processed_dir=str(dataset_root),
        raw_dir=str(tmp_path / "raw"),
        metadata_dir=str(metadata_dir),
        source_metadata_file=str(metadata_dir / "samples.csv"),
    )
    data["selection"]["language"] = language
    data["validation"]["parser"]["language"] = language.lower()
    data["source"].update(
        root=".",
        metadata_file="metadata/samples.csv",
        split_file="metadata/source_splits.csv",
    )
    data["output"].update(
        candidate_dir=str(output_root / "candidates"),
        selected_dir=str(output_root / "selected"),
        pairs_dir=str(output_root / "pairs"),
        split_dir=str(output_root / "splits"),
        reports_dir=str(reports_dir),
        config_snapshot_dir=str(output_root / "configs"),
        variant_sources_dir="variants",
        variant_registry_path="metadata/variant_registry.csv",
        variant_report_path=str(reports_dir / "variant-report.json"),
        pipeline_manifest_path=str(reports_dir / "artifacts.json"),
        final_dataset_path=str(output_root / "final_dataset.csv"),
        pipeline_report_path=str(reports_dir / "pipeline-report.json"),
        release_manifest_path=str(reports_dir / "release-manifest.json"),
    )

    config_dir = tmp_path / "config"
    config_dir.mkdir(parents=True, exist_ok=True)
    config_path = config_dir / "pipeline.json"
    config_path.write_text(json.dumps(data), encoding="utf-8")

    metadata_dir.mkdir(parents=True, exist_ok=True)
    with (metadata_dir / "samples.csv").open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=(
                "sample_id",
                "problem_id",
                "source_path",
                "status",
                "language",
            ),
        )
        writer.writeheader()
        writer.writerow(
            {
                "sample_id": "sample-1",
                "problem_id": "problem-1",
                "source_path": "sample.cpp",
                "status": "success",
                "language": language,
            }
        )

    return UnifiedPipelineConfig.load(config_path)


def make_loaded_sample(
    config,
    *,
    sample_id="sample-1",
    problem_id="problem-1",
    split="train",
    language=None,
):
    return SimpleNamespace(
        sample_id=sample_id,
        problem_id=problem_id,
        filename=f"{sample_id}.cpp",
        language=language or config.language,
        split=split,
        source_path=config.source_root / f"{sample_id}.cpp",
        source_text="int value() { return 1; }\n",
        file_size_bytes=28,
        source_id=f"lineage-{sample_id}",
        original_sample_id=None,
        sha256="a" * 64,
        schema_version="1.0.0",
    )


def publish_source_split(config):
    store = PipelineArtifactStore(config)
    source_metadata = store.prepare_source_split()
    outputs = store.expected_output_paths("source_split")
    outputs["source_splits"].parent.mkdir(parents=True, exist_ok=True)
    outputs["duplicate_groups"].parent.mkdir(
        parents=True,
        exist_ok=True,
    )
    outputs["split_report"].parent.mkdir(parents=True, exist_ok=True)
    outputs["source_splits"].write_text(
        "sample_id,problem_id,split,seed,method,duplicate_group_id,"
        "split_version,content_sha256\n"
        "sample-1,problem-1,train,42,test,,1.0.0,"
        "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa\n",
        encoding="utf-8",
    )
    outputs["duplicate_groups"].write_text(
        "duplicate_group_id,content_sha256,sample_count,sample_ids\n",
        encoding="utf-8",
    )
    outputs["split_report"].write_text(
        '{"status":"completed"}\n',
        encoding="utf-8",
    )
    store.publish_stage(
        stage="source_split",
        inputs={"source_metadata": source_metadata},
        outputs=outputs,
    )
    return store


def publish_sample_loading(config):
    store = PipelineArtifactStore(config)
    inputs = store.verify_stage_inputs("sample_loading")
    output = store.expected_output_paths("sample_loading")["sample_index"]
    persist_verified_json(
        output,
        {
            "schema_version": "loaded-samples/1.0.0",
            "samples": [
                {
                    "sample_id": "sample-1",
                    "problem_id": "problem-1",
                    "source_id": "lineage-sample-1",
                    "original_sample_id": None,
                    "language": config.language,
                    "split": "train",
                    "source_path": "sample.cpp",
                    "status": "success",
                    "sha256": "a" * 64,
                    "schema_version": "1.0.0",
                }
            ],
        },
    )
    store.publish_stage(
        stage="sample_loading",
        inputs=inputs,
        outputs={"sample_index": output},
    )
    return store


def create_variant_outputs(config):
    config.variants_root.mkdir(parents=True, exist_ok=True)
    variant_path = config.variants_root / "sample-1_v001.cpp"
    variant_content = "int main() {}\n"
    variant_path.write_text(variant_content, encoding="utf-8")
    config.registry_path.parent.mkdir(parents=True, exist_ok=True)
    fields = (
        "variant_id",
        "original_sample_id",
        "problem_id",
        "split",
        "variant_index",
        "transformation_type",
        "generation_seed",
        "validator_version",
        "validation_status",
        "source_path",
        "original_source_path",
        "source_hash",
        "created_at",
    )
    row = {
        "variant_id": "sample-1_v001",
        "original_sample_id": "sample-1",
        "problem_id": "problem-1",
        "split": "train",
        "variant_index": "1",
        "transformation_type": "whitespace",
        "generation_seed": "42",
        "validator_version": "V1+V2+V3",
        "validation_status": "PASS",
        "source_path": str(variant_path),
        "original_source_path": str(config.dataset_root / "sample.cpp"),
        "source_hash": hashlib.sha256(
            variant_content.encode("utf-8")
        ).hexdigest(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    with config.registry_path.open(
        "w",
        encoding="utf-8",
        newline="",
    ) as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerow(row)
