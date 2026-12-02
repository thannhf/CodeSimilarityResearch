from types import SimpleNamespace
from unittest.mock import Mock

from pipeline_test_support import (
    create_pipeline_config,
    create_variant_outputs,
    publish_source_split,
)
from src.data.variant_generation_cli import main


def build_runner_factory(result):
    runner = Mock()
    runner.run.return_value = result

    def create_runner(pipeline_config):
        create_variant_outputs(pipeline_config)
        return runner

    return Mock(side_effect=create_runner), runner


def ready_pipeline(tmp_path):
    config = create_pipeline_config(tmp_path)
    publish_source_split(config)
    return config


def test_main_exports_summary_json(tmp_path, capsys):
    config = ready_pipeline(tmp_path)
    batch_result = SimpleNamespace(
        master_seed=42,
        status="COMPLETED",
        samples_processed=2,
        samples_succeeded=2,
        samples_failed=0,
        variants_written=4,
        variants_registered=4,
        success_rate=1.0,
        errors=[],
    )
    runner_factory, _ = build_runner_factory(batch_result)
    loader = Mock()
    loader.load.return_value = []
    report_path = tmp_path / "reports" / "summary.json"

    exit_code = main(
        [
            "--config", str(config.config_path),
            "--split", "all",
            "--report-path", str(report_path),
        ],
        runner_factory=runner_factory,
        loader_factory=Mock(return_value=loader),
    )

    assert exit_code == 0
    assert report_path.exists()
    assert "Status: SUCCESS" in capsys.readouterr().out


def test_main_returns_nonzero_for_partial_run(tmp_path, capsys):
    config = ready_pipeline(tmp_path)
    batch_result = SimpleNamespace(
        master_seed=42,
        status="PARTIAL",
        samples_processed=2,
        samples_succeeded=0,
        samples_failed=1,
        samples_partial=1,
        variants_written=2,
        variants_registered=2,
        success_rate=0.0,
        errors=[
            SimpleNamespace(
                sample_id="bad_sample",
                error_type="ValueError",
                message="Invalid sample",
            )
        ],
    )
    runner_factory, _ = build_runner_factory(batch_result)
    loader = Mock()
    loader.load.return_value = []
    report_path = tmp_path / "summary.json"

    exit_code = main(
        [
            "--config", str(config.config_path),
            "--report-path", str(report_path),
        ],
        runner_factory=runner_factory,
        loader_factory=Mock(return_value=loader),
    )

    assert exit_code == 1
    assert report_path.exists()
    assert "Samples partially successful: 1" in capsys.readouterr().out
    assert '"samples_partial": 1' in report_path.read_text(encoding="utf-8")


def test_main_returns_nonzero_for_failed_run(tmp_path):
    config = ready_pipeline(tmp_path)
    batch_result = SimpleNamespace(
        master_seed=42,
        status="FAILED",
        samples_processed=2,
        samples_succeeded=0,
        samples_failed=2,
        variants_written=0,
        variants_registered=0,
        success_rate=0.0,
        errors=[],
    )
    runner_factory, _ = build_runner_factory(batch_result)
    loader = Mock()
    loader.load.return_value = []
    report_path = tmp_path / "summary.json"

    exit_code = main(
        [
            "--config", str(config.config_path),
            "--report-path", str(report_path),
        ],
        runner_factory=runner_factory,
        loader_factory=Mock(return_value=loader),
    )

    assert exit_code == 1
    assert report_path.exists()


def test_main_handles_runner_exception(tmp_path):
    config = ready_pipeline(tmp_path)
    runner = Mock()
    runner.run.side_effect = RuntimeError("runner crashed")
    loader = Mock()
    loader.load.return_value = []

    def create_runner(pipeline_config):
        create_variant_outputs(pipeline_config)
        return runner

    exit_code = main(
        [
            "--config", str(config.config_path),
            "--report-path", str(tmp_path / "summary.json"),
        ],
        runner_factory=Mock(side_effect=create_runner),
        loader_factory=Mock(return_value=loader),
    )

    assert exit_code == 1
