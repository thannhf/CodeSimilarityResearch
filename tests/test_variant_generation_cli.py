
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from src.data.variant_generation_cli import (
    build_parser,
    validate_cli_args,
    run_cli,
)
from pipeline_test_support import (
    create_pipeline_config,
    make_loaded_sample,
    publish_source_split,
)


def test_parser_defaults():
    parser = build_parser()
    args = parser.parse_args([])

    assert args.config == Path("config/pair_generation_config.json")
    assert args.dataset_root is None
    assert args.split is None
    assert args.seed is None


def test_parser_accepts_custom_arguments():
    parser = build_parser()

    args = parser.parse_args([
        "--dataset-root", "custom_dataset",
        "--split", "validation",
        "--language", "C",
        "--seed", "123",
        "--variants-root", "custom_variants",
        "--registry-path", "custom_registry.csv",
        "--report-path", "custom_report.json",
    ])

    assert args.dataset_root == Path("custom_dataset")
    assert args.split == "validation"
    assert args.language == "C"
    assert args.seed == 123
    assert args.variants_root == Path("custom_variants")
    assert args.registry_path == Path("custom_registry.csv")
    assert args.report_path == Path("custom_report.json")


def test_parser_accepts_all_split():
    args = build_parser().parse_args(["--split", "all"])
    assert args.split == "all"


def test_parser_rejects_invalid_split():
    parser = build_parser()

    with pytest.raises(SystemExit):
        parser.parse_args(["--split", "invalid"])


def test_validate_rejects_negative_seed(tmp_path):
    args = build_parser().parse_args([
        "--dataset-root", str(tmp_path),
        "--seed", "-1",
    ])

    with pytest.raises(ValueError, match="seed"):
        validate_cli_args(args)


def test_validate_rejects_missing_dataset_root(tmp_path):
    missing = tmp_path / "missing"

    args = build_parser().parse_args([
        "--dataset-root", str(missing),
    ])

    with pytest.raises(ValueError, match="not a directory"):
        validate_cli_args(args)


def test_validate_rejects_dataset_root_that_is_file(tmp_path):
    file_path = tmp_path / "dataset.csv"
    file_path.write_text("test", encoding="utf-8")

    args = build_parser().parse_args([
        "--dataset-root", str(file_path),
    ])

    with pytest.raises(ValueError, match="not a directory"):
        validate_cli_args(args)


def test_run_cli_filters_requested_split(tmp_path):
    config = create_pipeline_config(tmp_path)
    publish_source_split(config)
    train_sample = make_loaded_sample(
        config,
        sample_id="train_1",
        problem_id="1",
        split="train",
    )
    validation_sample = make_loaded_sample(
        config,
        sample_id="val_1",
        problem_id="1",
        split="validation",
    )

    loader = Mock()
    loader.load.return_value = [
        train_sample,
        validation_sample,
    ]

    loader_factory = Mock(return_value=loader)

    expected_result = SimpleNamespace(
        status="COMPLETED",
        samples_processed=1,
        samples_succeeded=1,
        samples_failed=0,
        variants_written=2,
        variants_registered=2,
    )

    runner = Mock()
    runner.run.return_value = expected_result

    runner_factory = Mock(return_value=runner)

    args = build_parser().parse_args([
        "--config", str(config.config_path),
        "--split", "train",
        "--seed", "123",
    ])

    result = run_cli(
        args=args,
        runner_factory=runner_factory,
        loader_factory=loader_factory,
    )

    assert result is expected_result
    loader_factory.assert_called_once_with(
        metadata_path=config.metadata_path,
        splits_path=config.splits_path,
        source_root=config.source_root,
        language=config.language,
    )
    loader.load.assert_called_once()

    passed_samples = runner.run.call_args.args[0]
    assert len(passed_samples) == 1
    assert passed_samples[0].sample_id == "train_1"

    runner_config = runner_factory.call_args.kwargs["pipeline_config"]
    assert runner_config.random_seed == 123
    assert runner_config.dataset_root == config.dataset_root
    assert runner_config.selected_splits == ("train",)


def test_run_cli_all_keeps_all_samples(tmp_path):
    config = create_pipeline_config(tmp_path)
    publish_source_split(config)
    samples = [
        make_loaded_sample(config, split="train", sample_id="a"),
        make_loaded_sample(config, split="validation", sample_id="b"),
        make_loaded_sample(config, split="test", sample_id="c"),
    ]

    loader = Mock()
    loader.load.return_value = samples

    runner = Mock()
    runner.run.return_value = "batch_result"

    args = build_parser().parse_args([
        "--config", str(config.config_path),
        "--split", "all",
    ])

    result = run_cli(
        args,
        runner_factory=Mock(return_value=runner),
        loader_factory=Mock(return_value=loader),
    )

    assert result == "batch_result"
    assert runner.run.call_args.args[0] == samples


def test_run_cli_preflights_metadata_before_creating_runner(tmp_path):
    tmp_path.mkdir(exist_ok=True)
    runner_factory = Mock()
    loader_factory = Mock()
    args = build_parser().parse_args(["--dataset-root", str(tmp_path)])

    with pytest.raises(ValueError, match="metadata file"):
        run_cli(args, runner_factory, loader_factory)

    runner_factory.assert_not_called()
    loader_factory.assert_not_called()


def test_run_cli_filters_configured_language(tmp_path):
    config = create_pipeline_config(tmp_path, language="C")
    publish_source_split(config)
    c_sample = make_loaded_sample(
        config,
        split="train",
        sample_id="c_sample",
        language="C",
    )
    cpp_sample = make_loaded_sample(
        config,
        split="train",
        sample_id="cpp_sample",
        language="CPP",
    )
    loader = Mock()
    loader.load.return_value = [c_sample, cpp_sample]
    runner = Mock()
    runner.run.return_value = "batch_result"
    args = build_parser().parse_args([
        "--config", str(config.config_path),
    ])

    result = run_cli(
        args,
        runner_factory=Mock(return_value=runner),
        loader_factory=Mock(return_value=loader),
    )

    assert result == "batch_result"
    assert runner.run.call_args.args[0] == [c_sample]


def test_missing_predecessor_manifest_prevents_loader_and_runner(tmp_path):
    config = create_pipeline_config(tmp_path)
    config.splits_path.parent.mkdir(parents=True, exist_ok=True)
    config.splits_path.write_text(
        "sample_id,problem_id,split\nsample-1,problem-1,train\n",
        encoding="utf-8",
    )
    loader_factory = Mock()
    runner_factory = Mock()
    args = build_parser().parse_args(
        ["--config", str(config.config_path)]
    )

    with pytest.raises(ValueError, match="manifest is missing"):
        run_cli(args, runner_factory, loader_factory)

    loader_factory.assert_not_called()
    runner_factory.assert_not_called()

