from argparse import Namespace
import json

import pandas as pd
import pytest

from src.evaluation.demo_data import make_demo_run
from src.evaluation.run import run_phase3


def make_args(runs, output, dataset=None, **overrides):
    values = {"run": runs, "output": output, "dataset": dataset, "bootstrap": 20, "seeds": 2, "seed": 42,
              "review_sample": 5}
    values.update(overrides)
    return Namespace(**values)


def test_full_pipeline_writes_every_artifact(tmp_path):
    make_demo_run(tmp_path / "a", tmp_path / "ds", problems=20, pairs_per_class=6)
    make_demo_run(tmp_path / "b", seed=11, problems=20, pairs_per_class=6)
    run_phase3(make_args([tmp_path / "a", tmp_path / "b"], tmp_path / "out", tmp_path / "ds"))

    out = tmp_path / "out"
    for name in ("results_summary.md", "phase3_manifest.json", "cross_run/test_results.csv"):
        assert (out / name).exists()
    tables = out / "runs" / "a" / "tables"
    for name in ("test_results", "threshold_strategies", "score_distribution", "errors", "by_generation_method",
                 "by_problem", "ablation_summary", "model_comparison", "calibration"):
        assert (tables / f"{name}.csv").exists() and (tables / f"{name}.tex").exists()
    assert (tables / "error_review_sample.csv").exists()
    assert (out / "runs" / "a" / "figures" / "roc_pr_test.png").stat().st_size > 0
    manifest = json.loads((out / "phase3_manifest.json").read_text())
    assert manifest["problem_clustered_bootstrap"] is True
    assert "a/features.csv" in manifest["inputs"]


def test_recomputed_errors_match_phase2_metrics(tmp_path):
    make_demo_run(tmp_path / "a", problems=20, pairs_per_class=6)
    run_phase3(make_args([tmp_path / "a"], tmp_path / "out", bootstrap=0))
    tables = tmp_path / "out" / "runs" / "a" / "tables"
    errors = pd.read_csv(tables / "errors.csv")
    stored = json.loads((tmp_path / "a" / "metrics.json").read_text())["metrics"]
    for model, entry in stored.items():
        counted = errors[(errors["model"] == model) & (errors["split"] == "test")]
        assert len(counted) == entry["test"]["fp"] + entry["test"]["fn"]


def test_traditional_only_run_is_supported(tmp_path):
    make_demo_run(tmp_path / "t", mode="traditional", problems=20, pairs_per_class=6)
    run_phase3(make_args([tmp_path / "t"], tmp_path / "out"))
    tables = tmp_path / "out" / "runs" / "t" / "tables"
    assert (tables / "test_results.csv").exists()
    assert not (tables / "ablation_summary.csv").exists()
    assert not (tables / "by_problem.csv").exists()


def test_existing_output_directory_is_not_overwritten(tmp_path):
    make_demo_run(tmp_path / "a", problems=20, pairs_per_class=6)
    (tmp_path / "out").mkdir()
    with pytest.raises(FileExistsError):
        run_phase3(make_args([tmp_path / "a"], tmp_path / "out", bootstrap=0))


def test_duplicate_run_names_are_rejected(tmp_path):
    make_demo_run(tmp_path / "x" / "run", problems=20, pairs_per_class=6)
    make_demo_run(tmp_path / "y" / "run", problems=20, pairs_per_class=6)
    with pytest.raises(ValueError, match="distinct names"):
        run_phase3(make_args([tmp_path / "x" / "run", tmp_path / "y" / "run"], tmp_path / "out", bootstrap=0))
