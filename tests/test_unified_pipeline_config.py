import copy
import json
from pathlib import Path

import pytest

from src.data.unified_pipeline_config import (
    UnifiedPipelineConfig,
    UnifiedPipelineConfigError,
)


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "pair_generation_config.json"


@pytest.fixture
def config_data():
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


@pytest.fixture
def write_config(tmp_path):
    def write(data):
        path = tmp_path / "pipeline.json"
        path.write_text(json.dumps(data), encoding="utf-8")
        return path

    return write


def test_loads_versioned_config_and_stable_fingerprint():
    config = UnifiedPipelineConfig.load(CONFIG_PATH)
    reloaded = UnifiedPipelineConfig.load(CONFIG_PATH)

    assert config.schema_version == "1.0.0"
    assert config.language == "CPP"
    assert config.selected_splits == ("train",)
    assert config.variant_quota.target_per_original == 2
    assert config.pair_quota.target_per_anchor == 3
    assert config.canonical_json == reloaded.canonical_json
    assert config.fingerprint == reloaded.fingerprint
    assert len(config.fingerprint) == 64


def test_language_override_uses_matching_compiler_profile():
    config = UnifiedPipelineConfig.load(CONFIG_PATH).with_overrides(
        language="cxx",
        split="all",
    )

    assert config.language == "CPP"
    assert config.compiler_profile["standard"] == "c++17"
    assert config.selected_splits == ("train", "validation", "test")


def test_missing_unified_setting_is_rejected(config_data, write_config):
    del config_data["pair_quota"]

    with pytest.raises(UnifiedPipelineConfigError, match="Missing"):
        UnifiedPipelineConfig.load(write_config(config_data))


def test_boolean_seed_and_infinite_quota_ratio_are_rejected(
    config_data,
    write_config,
):
    data = copy.deepcopy(config_data)
    data["reproducibility"]["seed"] = True
    with pytest.raises(UnifiedPipelineConfigError, match="integer"):
        UnifiedPipelineConfig.load(write_config(data))

    data = copy.deepcopy(config_data)
    data["pair_quota"]["target_ratio"] = float("inf")
    data["pair_selection"]["target_ratio"] = float("inf")
    with pytest.raises(UnifiedPipelineConfigError, match="positive"):
        UnifiedPipelineConfig.load(write_config(data))


@pytest.mark.parametrize(
    ("mutate", "message"),
    [
        (
            lambda data: data["selection"].update(language="Rust"),
            "Unsupported language",
        ),
        (
            lambda data: data["selection"].update(splits=["development"]),
            "Invalid split",
        ),
        (
            lambda data: data["dataset"].update(root="../outside"),
            "parent traversal",
        ),
        (
            lambda data: data["variants"].update(target_per_original=3),
            "cannot exceed maximum",
        ),
        (
            lambda data: data["pair_quota"].update(target_per_anchor=4),
            "conflicts",
        ),
        (
            lambda data: data["release"].update(
                require_verified_persistence=False
            ),
            "must require",
        ),
        (
            lambda data: data["output"].update(
                variant_sources_dir="metadata"
            ),
            "overlaps dataset metadata",
        ),
        (
            lambda data: data["output"].update(
                pairs_dir="data/processed"
            ),
            "must not overlap dataset.root",
        ),
    ],
)
def test_invalid_and_conflicting_settings_are_rejected(
    config_data,
    write_config,
    mutate,
    message,
):
    data = copy.deepcopy(config_data)
    mutate(data)

    with pytest.raises(UnifiedPipelineConfigError, match=message):
        UnifiedPipelineConfig.load(write_config(data))


def test_legacy_adapter_explicitly_fills_unified_sections(
    config_data,
    write_config,
):
    for key in (
        "schema_version",
        "source",
        "selection",
        "pair_quota",
        "release",
    ):
        config_data.pop(key)
    for key in (
        "variant_sources_dir",
        "variant_registry_path",
        "variant_report_path",
    ):
        config_data["output"].pop(key)
    config_data["validation"].pop("compiler_profiles")
    config_data["dataset"]["metadata_dir"] = (
        "data/processed/poj104/custom_metadata"
    )
    config_data["dataset"]["source_metadata_file"] = (
        "data/processed/poj104/custom_metadata/source.csv"
    )

    config = UnifiedPipelineConfig.from_legacy_pair_config(
        write_config(config_data)
    )

    assert config.schema_version == config_data["config_version"]
    assert config.language == "CPP"
    assert config.selected_splits == ("train",)
    assert config.metadata_path.name == "source.csv"
    assert config.splits_path.name == "source_splits.csv"


def test_runtime_input_validation_checks_required_files(tmp_path):
    config = UnifiedPipelineConfig.load(CONFIG_PATH).with_overrides(
        dataset_root=tmp_path
    )

    with pytest.raises(UnifiedPipelineConfigError, match="metadata file"):
        config.validate_runtime_inputs()

    metadata_dir = tmp_path / "metadata"
    metadata_dir.mkdir()
    (metadata_dir / "samples.csv").write_text("sample_id\n", encoding="utf-8")
    (metadata_dir / "source_splits.csv").write_text(
        "sample_id,split\n",
        encoding="utf-8",
    )
    config.validate_runtime_inputs()
