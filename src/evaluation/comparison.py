"""III.8: statistical comparison between models (paired bootstrap, McNemar) and across runs."""

from __future__ import annotations

from collections.abc import Sequence
from math import comb

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

from src.evaluation.loading import FUSION_MODELS, MODEL_LABELS, RunResults
from src.evaluation.metrics import bootstrap_samples, evaluation_table, percentile_interval


def mcnemar_exact(correct_a: np.ndarray, correct_b: np.ndarray) -> dict:
    """Exact two-sided McNemar test on the pairs where exactly one model is right."""
    only_a = int(np.sum(correct_a & ~correct_b))
    only_b = int(np.sum(~correct_a & correct_b))
    discordant = only_a + only_b
    if discordant == 0:
        return {"only_a_correct": 0, "only_b_correct": 0, "mcnemar_p": 1.0}
    tail = sum(comb(discordant, k) for k in range(min(only_a, only_b) + 1)) / 2 ** discordant
    return {"only_a_correct": only_a, "only_b_correct": only_b, "mcnemar_p": min(1.0, 2 * tail)}


def paired_bootstrap(labels: np.ndarray, scores_a: np.ndarray, scores_b: np.ndarray, statistic,
                     groups: np.ndarray | None, n_boot: int, seed: int) -> dict:
    """Difference statistic(a) - statistic(b) on shared resamples, with a percentile interval and p-value."""
    deltas = []
    for rows in bootstrap_samples(len(labels), groups, n_boot, seed):
        if 0 < labels[rows].sum() < len(rows):
            deltas.append(statistic(labels[rows], scores_a[rows]) - statistic(labels[rows], scores_b[rows]))
    deltas = np.asarray(deltas, dtype=float)
    low, high = percentile_interval(deltas)
    p = 2 * min((deltas <= 0).mean(), (deltas >= 0).mean()) if len(deltas) else float("nan")
    return {"delta_low": low, "delta_high": high, "bootstrap_p": float(min(1.0, p))}


def best_on_validation(run: RunResults, names: Sequence[str]) -> str:
    validation = run.split_frame("validation")
    return max(names, key=lambda name: average_precision_score(validation["label"], validation[name]))


def default_comparisons(run: RunResults) -> list[tuple[str, str]]:
    """Fine-tuned vs pretrained, fusion vs the strongest single branch, and fusion vs best traditional."""
    pairs = []
    if {"finetuned_cosine", "pretrained_cosine"} <= set(run.models):
        pairs.append(("finetuned_cosine", "pretrained_cosine"))
    traditional = [name for name in run.models if name in ("token_jaccard", "winnowing", "gst", "ast_similarity")]
    single = [name for name in run.models if name not in FUSION_MODELS]
    for fusion in run.fusion_models():
        pairs.append((fusion, best_on_validation(run, single)))
        if traditional:
            pairs.append((fusion, best_on_validation(run, traditional)))
    if len(run.fusion_models()) == 2:
        pairs.append(tuple(run.fusion_models()))
    if "finetuned_cosine" in run.models and traditional:
        pairs.append(("finetuned_cosine", best_on_validation(run, traditional)))
    return list(dict.fromkeys(pairs))


def compare_models(run: RunResults, pairs: Sequence[tuple[str, str]], split: str = "test",
                   n_boot: int = 1000, seed: int = 42) -> pd.DataFrame:
    rows = []
    groups = run.cluster_ids(split)
    for model_a, model_b in pairs:
        labels, scores_a = run.split_arrays(split, model_a)
        _, scores_b = run.split_arrays(split, model_b)
        correct_a = (scores_a >= run.thresholds[model_a]) == (labels == 1)
        correct_b = (scores_b >= run.thresholds[model_b]) == (labels == 1)
        row = {
            "run": run.name, "split": split, "model_a": model_a, "model_b": model_b,
            "label_a": MODEL_LABELS.get(model_a, model_a), "label_b": MODEL_LABELS.get(model_b, model_b),
            **mcnemar_exact(correct_a, correct_b),
        }
        for name, statistic in (("average_precision", average_precision_score), ("roc_auc", roc_auc_score)):
            row[f"{name}_a"] = float(statistic(labels, scores_a))
            row[f"{name}_b"] = float(statistic(labels, scores_b))
            row[f"{name}_delta"] = row[f"{name}_a"] - row[f"{name}_b"]
            interval = paired_bootstrap(labels, scores_a, scores_b, statistic, groups, n_boot, seed)
            row.update({f"{name}_{key}": value for key, value in interval.items()})
        rows.append(row)
    return pd.DataFrame(rows)


def cross_run_table(runs: Sequence[RunResults], split: str = "test", n_boot: int = 1000,
                    seed: int = 42) -> pd.DataFrame:
    """Same metrics for every model of every run, e.g. CodeBERT vs UniXcoder."""
    return pd.concat([evaluation_table(run, split, n_boot=n_boot, seed=seed) for run in runs], ignore_index=True)
