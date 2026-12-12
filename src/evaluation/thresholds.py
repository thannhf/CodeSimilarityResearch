"""III.3: threshold sweeps, selection strategies, stability and probability calibration."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, precision_recall_curve

from src.evaluation.loading import MODEL_LABELS, RunResults
from src.evaluation.metrics import classification_metrics

# (name, kind, target). Thresholds are always chosen on validation, never on test.
STRATEGIES = (
    ("max_f1", "f1", None),
    ("precision_0.95", "precision", 0.95),
    ("precision_0.99", "precision", 0.99),
    ("recall_0.95", "recall", 0.95),
)


def threshold_sweep(labels: np.ndarray, scores: np.ndarray, points: int = 201) -> pd.DataFrame:
    grid = np.linspace(scores.min(), scores.max(), points)
    rows = [classification_metrics(labels, scores, float(t)) for t in grid]
    return pd.DataFrame(rows)[["threshold", "precision", "recall", "f1", "fpr", "accuracy"]]


def select_threshold(labels: np.ndarray, scores: np.ndarray, kind: str, target: float | None) -> float | None:
    """Pick a threshold on the given data. Returns None when the target cannot be reached."""
    precision, recall, thresholds = precision_recall_curve(labels, scores)
    precision, recall = precision[:-1], recall[:-1]
    if kind == "f1":
        denominator = precision + recall
        f1 = np.divide(2 * precision * recall, denominator, out=np.zeros_like(denominator), where=denominator > 0)
        return float(thresholds[np.flatnonzero(np.isclose(f1, f1.max(), rtol=0, atol=1e-12))[-1]])
    if kind == "precision":
        ok = np.flatnonzero(precision >= target)
        # Highest recall among thresholds that meet the precision floor.
        return float(thresholds[ok[np.argmax(recall[ok])]]) if len(ok) else None
    if kind == "recall":
        ok = np.flatnonzero(recall >= target)
        return float(thresholds[ok[np.argmax(precision[ok])]]) if len(ok) else None
    raise ValueError(f"Unknown threshold strategy: {kind}")


def strategy_table(run: RunResults, models: Sequence[str] | None = None) -> pd.DataFrame:
    """Each strategy picks its threshold on validation; both splits are scored with it."""
    rows = []
    for model in models or run.models:
        validation_labels, validation_scores = run.split_arrays("validation", model)
        test_labels, test_scores = run.split_arrays("test", model)
        candidates = [("phase2_stored", run.thresholds[model])]
        candidates += [(name, select_threshold(validation_labels, validation_scores, kind, target))
                       for name, kind, target in STRATEGIES]
        for name, threshold in candidates:
            row = {"run": run.name, "model": model, "label": MODEL_LABELS.get(model, model),
                   "strategy": name, "threshold": threshold}
            if threshold is None:
                rows.append(row)
                continue
            for split, labels, scores in (
                ("validation", validation_labels, validation_scores), ("test", test_labels, test_scores),
            ):
                metrics = classification_metrics(labels, scores, threshold)
                row.update({f"{split}_{key}": metrics[key] for key in ("precision", "recall", "f1", "fpr")})
            rows.append(row)
    return pd.DataFrame(rows)


def stability_table(run: RunResults, models: Sequence[str] | None = None) -> pd.DataFrame:
    """Gap between test F1 at the validation threshold and the best F1 any test threshold could give."""
    rows = []
    for model in models or run.models:
        labels, scores = run.split_arrays("test", model)
        validation_threshold = run.thresholds[model]
        oracle = select_threshold(labels, scores, "f1", None)
        achieved = classification_metrics(labels, scores, validation_threshold)["f1"]
        best = classification_metrics(labels, scores, oracle)["f1"]
        rows.append({
            "run": run.name, "model": model, "validation_threshold": validation_threshold,
            "oracle_test_threshold": oracle, "test_f1_at_validation_threshold": achieved,
            "oracle_test_f1": best, "f1_gap": best - achieved,
        })
    return pd.DataFrame(rows)


def reliability_table(labels: np.ndarray, probabilities: np.ndarray, bins: int = 10) -> pd.DataFrame:
    edges = np.linspace(0, 1, bins + 1)
    index = np.clip(np.digitize(probabilities, edges[1:-1]), 0, bins - 1)
    rows = []
    for b in range(bins):
        mask = index == b
        if mask.any():
            rows.append({"bin": b, "count": int(mask.sum()), "mean_predicted": float(probabilities[mask].mean()),
                         "observed_rate": float(labels[mask].mean())})
    return pd.DataFrame(rows)


def calibration_summary(run: RunResults) -> pd.DataFrame:
    """Brier score on test for raw probabilities versus Platt and isotonic calibrators fit on validation."""
    rows = []
    for model in run.fusion_models():
        validation_labels, validation_scores = run.split_arrays("validation", model)
        test_labels, test_scores = run.split_arrays("test", model)
        platt = LogisticRegression().fit(validation_scores.reshape(-1, 1), validation_labels)
        isotonic = IsotonicRegression(out_of_bounds="clip").fit(validation_scores, validation_labels)
        variants = {
            "raw": test_scores,
            "platt": platt.predict_proba(test_scores.reshape(-1, 1))[:, 1],
            "isotonic": isotonic.predict(test_scores),
        }
        for name, probabilities in variants.items():
            rows.append({"run": run.name, "model": model, "calibration": name,
                         "test_brier": float(brier_score_loss(test_labels, probabilities))})
    return pd.DataFrame(rows)
