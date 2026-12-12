"""III.4-III.6: score distributions, error analysis and grouped (problem / transformation) analysis."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from src.evaluation.loading import MODEL_LABELS, RunResults

BORDERLINE_MARGIN = 0.05


def overlap_coefficient(positive: np.ndarray, negative: np.ndarray, bins: int = 50) -> float:
    """Shared area of the two normalised score histograms: 0 is separable, 1 is identical."""
    low = min(positive.min(), negative.min())
    high = max(positive.max(), negative.max())
    if high == low:
        return 1.0
    edges = np.linspace(low, high, bins + 1)
    p, _ = np.histogram(positive, edges)
    n, _ = np.histogram(negative, edges)
    return float(np.minimum(p / p.sum(), n / n.sum()).sum())


def cohens_d(positive: np.ndarray, negative: np.ndarray) -> float:
    pooled = np.sqrt(((len(positive) - 1) * positive.var(ddof=1) + (len(negative) - 1) * negative.var(ddof=1))
                     / (len(positive) + len(negative) - 2))
    return float((positive.mean() - negative.mean()) / pooled) if pooled else float("nan")


def distribution_table(run: RunResults, split: str = "test") -> pd.DataFrame:
    rows = []
    for model in run.models:
        labels, scores = run.split_arrays(split, model)
        positive, negative = scores[labels == 1], scores[labels == 0]
        rows.append({
            "run": run.name, "split": split, "model": model, "label": MODEL_LABELS.get(model, model),
            "positive_mean": positive.mean(), "positive_median": np.median(positive), "positive_std": positive.std(ddof=1),
            "negative_mean": negative.mean(), "negative_median": np.median(negative), "negative_std": negative.std(ddof=1),
            "cohens_d": cohens_d(positive, negative), "overlap": overlap_coefficient(positive, negative),
            "roc_auc": float(roc_auc_score(labels, scores)),
        })
    return pd.DataFrame(rows)


def correlation_table(run: RunResults, split: str = "test") -> pd.DataFrame:
    return run.split_frame(split)[list(run.models)].corr(method="spearman")


def prediction_frame(run: RunResults, model: str, split: str) -> pd.DataFrame:
    frame = run.split_frame(split).copy()
    frame["prediction"] = (frame[model] >= run.thresholds[model]).astype(int)
    frame["correct"] = frame["prediction"] == frame["label"]
    return frame


def group_table(run: RunResults, models: Sequence[str], by: str = "generation_method",
                split: str = "test") -> pd.DataFrame:
    """Correct-decision rate per group. For one-class groups this is recall (positives) or specificity."""
    rows = []
    for model in models:
        frame = prediction_frame(run, model, split)
        for key, group in frame.groupby(by):
            rows.append({
                "run": run.name, "split": split, "model": model, by: key, "count": len(group),
                "positive_share": float(group["label"].mean()), "mean_score": float(group[model].mean()),
                "correct_rate": float(group["correct"].mean()),
            })
    return pd.DataFrame(rows)


def problem_table(run: RunResults, models: Sequence[str], split: str = "test") -> pd.DataFrame:
    """Per-problem recall and false-positive rate. A cross-problem negative counts for both of its problems."""
    if not run.has_problems:
        raise ValueError("Problem ids are needed: pass the frozen dataset directory (--dataset)")
    rows = []
    for model in models:
        frame = prediction_frame(run, model, split)
        long = pd.concat([
            frame.assign(problem=frame["problem_a_id"]),
            frame[frame["problem_a_id"] != frame["problem_b_id"]].assign(problem=frame["problem_b_id"]),
        ])
        for problem, group in long.groupby("problem"):
            positives, negatives = group[group["label"] == 1], group[group["label"] == 0]
            rows.append({
                "run": run.name, "split": split, "model": model, "problem": problem,
                "positives": len(positives), "negatives": len(negatives),
                "recall": float(positives["correct"].mean()) if len(positives) else float("nan"),
                "false_positive_rate": float(1 - negatives["correct"].mean()) if len(negatives) else float("nan"),
                "accuracy": float(group["correct"].mean()),
            })
    return pd.DataFrame(rows)


def error_table(run: RunResults, models: Sequence[str] | None = None,
                splits: Sequence[str] = ("validation", "test")) -> pd.DataFrame:
    """Recomputed false positives / negatives, with which other branches decided correctly."""
    models = tuple(models or run.models)
    branches = run.branch_models()
    correct = {
        name: ((run.features[name] >= run.thresholds[name]).astype(int) == run.features["label"])
        for name in run.models
    }
    rows = []
    for model in models:
        for split in splits:
            frame = prediction_frame(run, model, split)
            for index, row in frame[~frame["correct"]].iterrows():
                peers = [name for name in branches if name != model]
                rescuers = [name for name in peers if correct[name].loc[index]]
                rows.append({
                    "run": run.name, "split": split, "model": model, "pair_id": row["pair_id"],
                    "label": int(row["label"]), "error": "false_positive" if row["prediction"] else "false_negative",
                    "score": float(row[model]), "threshold": run.thresholds[model],
                    "generation_method": row["generation_method"], "ast_parse_error": bool(row["ast_parse_error"]),
                    "branches_correct": "|".join(rescuers),
                    "cause": classify_cause(row, model, run.thresholds[model], rescuers, len(peers)),
                })
    return pd.DataFrame(rows)


def classify_cause(row: pd.Series, model: str, threshold: float, rescuers: list[str], peers: int) -> str:
    """Automatic first-pass cause label. Manual review refines it (see review_sample)."""
    if row["ast_parse_error"]:
        return "ast_parse_error"
    if abs(row[model] - threshold) <= BORDERLINE_MARGIN:
        return "borderline_score"
    if not rescuers:
        return "all_branches_wrong"
    return "model_specific_error" if len(rescuers) == peers else "branches_disagree"


def cause_summary(errors: pd.DataFrame) -> pd.DataFrame:
    return (errors.groupby(["run", "split", "model", "error", "cause"]).size().rename("count").reset_index())


def review_sample(errors: pd.DataFrame, model: str, split: str = "test", per_type: int = 40,
                  seed: int = 42) -> pd.DataFrame:
    """Reproducible sample of the model's errors for manual cause labelling."""
    subset = errors[(errors["model"] == model) & (errors["split"] == split)]
    parts = [group.sample(min(per_type, len(group)), random_state=seed) for _, group in subset.groupby("error")]
    sample = pd.concat(parts) if parts else subset
    sample = sample.sort_values(["error", "pair_id"]).copy()
    sample["manual_cause"] = ""
    sample["notes"] = ""
    return sample
