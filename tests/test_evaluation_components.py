import numpy as np
import pandas as pd
import pytest

from src.evaluation.ablation import ablation_configs, run_ablation, summarize_ablation, training_rows
from src.evaluation.analysis import classify_cause, cohens_d, overlap_coefficient
from src.evaluation.comparison import mcnemar_exact, paired_bootstrap
from src.evaluation.demo_data import make_demo_run
from src.evaluation.loading import attach_problems, load_run
from src.evaluation.metrics import (
    bootstrap_samples, classification_metrics, operating_points, ranking_metrics,
)
from src.evaluation.report import to_latex, to_markdown
from src.evaluation.thresholds import reliability_table, select_threshold, threshold_sweep


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    root = tmp_path_factory.mktemp("phase3")
    make_demo_run(root / "run", root / "dataset", problems=20, pairs_per_class=6)
    return root


def test_classification_metrics_known_values():
    labels = np.array([1, 1, 1, 0, 0, 0])
    scores = np.array([0.9, 0.8, 0.2, 0.7, 0.1, 0.0])
    m = classification_metrics(labels, scores, 0.5)
    assert (m["tp"], m["fp"], m["tn"], m["fn"]) == (2, 1, 2, 1)
    assert m["precision"] == pytest.approx(2 / 3)
    assert m["recall"] == pytest.approx(2 / 3)
    assert m["f1"] == pytest.approx(2 / 3)
    assert m["fpr"] == pytest.approx(1 / 3)
    assert m["accuracy"] == pytest.approx(4 / 6)


def test_classification_metrics_without_predicted_positives():
    m = classification_metrics(np.array([1, 0]), np.array([0.1, 0.2]), 0.9)
    assert m["precision"] == 0.0 and m["f1"] == 0.0 and m["mcc"] == 0.0


def test_ranking_metrics_perfect_and_single_class():
    perfect = ranking_metrics(np.array([0, 0, 1, 1]), np.array([0.1, 0.2, 0.8, 0.9]))
    assert perfect == {"roc_auc": 1.0, "average_precision": 1.0}
    assert np.isnan(ranking_metrics(np.array([1, 1]), np.array([0.2, 0.3]))["roc_auc"])


def test_operating_points():
    labels = np.array([0, 0, 0, 0, 1, 1, 1, 1])
    scores = np.array([0.1, 0.2, 0.3, 0.6, 0.5, 0.7, 0.8, 0.9])
    points = operating_points(labels, scores, recall_target=1.0, fpr_target=0.0)
    assert points["fpr_at_recall_1.00"] == pytest.approx(0.25)
    assert points["recall_at_fpr_0.00"] == pytest.approx(0.75)


def test_group_bootstrap_keeps_groups_whole():
    groups = np.array(["a", "a", "b", "b", "b", "c"])
    for rows in bootstrap_samples(len(groups), groups, 25, seed=1):
        counts = np.bincount(rows, minlength=len(groups))
        assert counts[0] == counts[1]
        assert counts[2] == counts[3] == counts[4]


def test_bootstrap_is_reproducible():
    first = bootstrap_samples(50, None, 5, seed=3)
    second = bootstrap_samples(50, None, 5, seed=3)
    assert all(np.array_equal(a, b) for a, b in zip(first, second))


def test_select_threshold_strategies():
    labels = np.array([0, 0, 0, 1, 1, 1, 1])
    scores = np.array([0.1, 0.4, 0.6, 0.5, 0.7, 0.8, 0.9])
    assert select_threshold(labels, scores, "precision", 1.0) == pytest.approx(0.7)
    assert select_threshold(labels, scores, "recall", 1.0) == pytest.approx(0.5)
    assert select_threshold(labels, scores, "precision", 1.01) is None
    with pytest.raises(ValueError):
        select_threshold(labels, scores, "unknown", None)


def test_threshold_sweep_and_reliability_shapes():
    labels = np.array([0, 1, 0, 1, 1, 0])
    scores = np.array([0.1, 0.9, 0.3, 0.7, 0.6, 0.2])
    assert len(threshold_sweep(labels, scores, points=11)) == 11
    table = reliability_table(labels, scores, bins=5)
    assert table["count"].sum() == len(labels)


def test_mcnemar_exact():
    all_right = np.ones(10, dtype=bool)
    assert mcnemar_exact(all_right, all_right)["mcnemar_p"] == 1.0
    one_sided = mcnemar_exact(np.zeros(5, dtype=bool), np.ones(5, dtype=bool))
    assert one_sided["only_b_correct"] == 5 and one_sided["mcnemar_p"] == pytest.approx(2 / 32)
    balanced = mcnemar_exact(np.array([True, False, True, False, True, False]),
                             np.array([False, True, False, True, False, True]))
    assert balanced["mcnemar_p"] == 1.0


def test_paired_bootstrap_detects_clear_difference():
    rng = np.random.default_rng(0)
    labels = np.repeat([0, 1], 200)
    good = labels + rng.normal(0, 0.3, 400)
    bad = rng.normal(0, 1, 400)
    from sklearn.metrics import roc_auc_score
    result = paired_bootstrap(labels, good, bad, roc_auc_score, None, 100, 1)
    assert result["delta_low"] > 0 and result["bootstrap_p"] < 0.05


def test_overlap_and_effect_size():
    low, high = np.linspace(0, 0.3, 50), np.linspace(0.7, 1, 50)
    assert overlap_coefficient(low, high) == 0.0
    assert overlap_coefficient(low, low) == pytest.approx(1.0)
    assert cohens_d(high, low) > 5


def test_classify_cause_priorities():
    row = pd.Series({"ast_parse_error": False, "m": 0.52})
    assert classify_cause(pd.Series({"ast_parse_error": True, "m": 0.9}), "m", 0.5, [], 3) == "ast_parse_error"
    assert classify_cause(row, "m", 0.5, [], 3) == "borderline_score"
    far = pd.Series({"ast_parse_error": False, "m": 0.9})
    assert classify_cause(far, "m", 0.5, [], 3) == "all_branches_wrong"
    assert classify_cause(far, "m", 0.5, ["a"], 3) == "branches_disagree"
    assert classify_cause(far, "m", 0.5, ["a", "b", "c"], 3) == "model_specific_error"


def test_load_run_reads_thresholds_and_models(demo):
    run = load_run(demo / "run")
    assert run.models[-2:] == ("logistic_regression", "gradient_boosting")
    assert run.thresholds["logistic_regression"] == pytest.approx(
        run.report["metrics"]["logistic_regression"]["threshold"])
    assert run.selected_model() == run.report["selected_fusion"]


def test_load_run_recomputes_thresholds_without_metrics_json(demo, tmp_path):
    copy = tmp_path / "copy"
    copy.mkdir()
    (copy / "features.csv").write_bytes((demo / "run" / "features.csv").read_bytes())
    run = load_run(copy)
    stored = load_run(demo / "run")
    assert run.thresholds == pytest.approx(stored.thresholds)


@pytest.mark.parametrize("mutation, message", [
    (lambda f: f.drop(columns=["label"]), "missing columns"),
    (lambda f: pd.concat([f, f.iloc[[0]]]), "duplicate pair_id"),
    (lambda f: f.assign(split=f["split"].replace("test", "holdout")), "unknown splits"),
    (lambda f: f.assign(gst=np.where(f.index == 0, np.nan, f["gst"])), "finite"),
])
def test_load_run_rejects_invalid_features(demo, tmp_path, mutation, message):
    features = pd.read_csv(demo / "run" / "features.csv")
    mutation(features).to_csv(tmp_path / "features.csv", index=False)
    with pytest.raises(ValueError, match=message):
        load_run(tmp_path)


def test_attach_problems_requires_every_pair(demo, tmp_path):
    index = pd.read_csv(demo / "dataset" / "pair_index.csv").iloc[:-1]
    (tmp_path / "ds").mkdir()
    index.to_csv(tmp_path / "ds" / "pair_index.csv", index=False)
    with pytest.raises(ValueError, match="missing from the dataset"):
        attach_problems(load_run(demo / "run"), tmp_path / "ds")


def test_ablation_configs_and_training_rows(demo):
    run = load_run(demo / "run")
    configs = ablation_configs(run)
    assert configs["full"] == ("token_jaccard", "winnowing", "gst", "ast_similarity", "finetuned_cosine")
    assert configs["without_gst"] == tuple(f for f in configs["full"] if f != "gst")
    rows, source = training_rows(run)
    assert source == "fusion_partition"
    assert set(run.features.iloc[rows]["split"]) == {"train"}


def test_ablation_summary_full_has_zero_delta(demo):
    run = load_run(demo / "run")
    summary = summarize_ablation(run_ablation(run, seeds=2))
    full = summary[summary["config"] == "full"]
    assert (full["test_average_precision_delta_vs_full"] == 0).all()
    assert set(summary["fusion"]) == {"logistic_regression", "gradient_boosting"}


def test_ablation_falls_back_to_train_split_without_partition(demo, tmp_path):
    run = load_run(demo / "run")
    run.partition = None
    rows, source = training_rows(run)
    assert source == "train_split" and len(rows) == (run.features["split"] == "train").sum()


def test_report_formatting_escapes_latex():
    table = pd.DataFrame({"model_name": ["a_b"], "score": [0.12345]})
    latex = to_latex(table, "Caption 50%", "tab:x")
    assert r"a\_b" in latex and r"Caption 50\%" in latex and "0.123" in latex
    assert to_markdown(table).splitlines()[1] == "| --- | --- |"
