"""III.1-III.2: metric definitions, operating points and bootstrap confidence intervals."""

from __future__ import annotations

from collections.abc import Callable, Sequence

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score, roc_curve

from src.evaluation.loading import MODEL_LABELS, RunResults

Statistic = Callable[[np.ndarray, np.ndarray], float]


def classification_metrics(labels: np.ndarray, scores: np.ndarray, threshold: float) -> dict:
    """Threshold-dependent metrics. A pair is flagged as plagiarism when score >= threshold."""
    predicted = scores >= threshold
    positive = labels == 1
    tp = int(np.sum(predicted & positive))
    fp = int(np.sum(predicted & ~positive))
    fn = int(np.sum(~predicted & positive))
    tn = int(np.sum(~predicted & ~positive))
    recall = tp / (tp + fn) if tp + fn else 0.0
    specificity = tn / (tn + fp) if tn + fp else 0.0
    root = np.sqrt(float(tp + fp) * (tp + fn) * (tn + fp) * (tn + fn))
    return {
        "count": len(labels), "threshold": float(threshold),
        "accuracy": (tp + tn) / len(labels),
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": recall, "specificity": specificity,
        "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0,
        "balanced_accuracy": (recall + specificity) / 2,
        "fpr": fp / (fp + tn) if fp + tn else 0.0,
        "mcc": (tp * tn - fp * fn) / root if root else 0.0,
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
    }


def ranking_metrics(labels: np.ndarray, scores: np.ndarray) -> dict:
    """Threshold-free metrics. These are the primary measures for ranking models."""
    if len(np.unique(labels)) < 2:
        return {"roc_auc": float("nan"), "average_precision": float("nan")}
    return {
        "roc_auc": float(roc_auc_score(labels, scores)),
        "average_precision": float(average_precision_score(labels, scores)),
    }


def operating_points(labels: np.ndarray, scores: np.ndarray, recall_target: float = 0.95,
                     fpr_target: float = 0.01) -> dict:
    """FPR needed to reach a recall target, and recall available at a false-positive budget."""
    fpr, tpr, _ = roc_curve(labels, scores)
    reachable = fpr[tpr >= recall_target]
    affordable = tpr[fpr <= fpr_target]
    return {
        f"fpr_at_recall_{recall_target:.2f}": float(reachable.min()) if len(reachable) else float("nan"),
        f"recall_at_fpr_{fpr_target:.2f}": float(affordable.max()) if len(affordable) else 0.0,
    }


def bootstrap_samples(size: int, groups: np.ndarray | None, n_boot: int, seed: int) -> list[np.ndarray]:
    """Row-index resamples. With groups (problem ids), whole groups are resampled together."""
    rng = np.random.default_rng(seed)
    if groups is None:
        return [rng.integers(0, size, size) for _ in range(n_boot)]
    order = np.argsort(groups, kind="stable")
    _, starts = np.unique(groups[order], return_index=True)
    members = np.split(order, starts[1:])
    return [
        np.concatenate([members[i] for i in rng.integers(0, len(members), len(members))])
        for _ in range(n_boot)
    ]


def bootstrap_values(samples: Sequence[np.ndarray], labels: np.ndarray, scores: np.ndarray,
                     statistic: Statistic) -> np.ndarray:
    """Statistic on every resample, skipping resamples that contain a single class."""
    values = [
        statistic(labels[rows], scores[rows]) for rows in samples if 0 < labels[rows].sum() < len(rows)
    ]
    return np.asarray(values, dtype=float)


def percentile_interval(values: np.ndarray, confidence: float = 0.95) -> tuple[float, float]:
    if len(values) == 0:
        return float("nan"), float("nan")
    tail = (1 - confidence) / 2 * 100
    return float(np.percentile(values, tail)), float(np.percentile(values, 100 - tail))


def _f1_at(threshold: float) -> Statistic:
    return lambda labels, scores: classification_metrics(labels, scores, threshold)["f1"]


def evaluation_table(run: RunResults, split: str, *, n_boot: int = 1000, seed: int = 42,
                     models: Sequence[str] | None = None) -> pd.DataFrame:
    """One row per model: metrics at the Phase II threshold plus bootstrap intervals."""
    rows = []
    groups = run.cluster_ids(split)
    for model in models or run.models:
        labels, scores = run.split_arrays(split, model)
        threshold = run.thresholds[model]
        row = {
            "run": run.name, "split": split, "model": model, "label": MODEL_LABELS.get(model, model),
            **classification_metrics(labels, scores, threshold), **ranking_metrics(labels, scores),
            **operating_points(labels, scores),
        }
        if n_boot:
            samples = bootstrap_samples(len(labels), groups, n_boot, seed)
            for name, statistic in (
                ("average_precision", average_precision_score), ("roc_auc", roc_auc_score),
                ("f1", _f1_at(threshold)),
            ):
                low, high = percentile_interval(bootstrap_values(samples, labels, scores, statistic))
                row[f"{name}_ci_low"], row[f"{name}_ci_high"] = low, high
        rows.append(row)
    return pd.DataFrame(rows)
