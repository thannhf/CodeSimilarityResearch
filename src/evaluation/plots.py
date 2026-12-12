"""III.9: figures. Every function writes PNG (and SVG) files and returns nothing."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import precision_recall_curve, roc_curve  # noqa: E402

from src.evaluation.loading import MODEL_LABELS, RunResults  # noqa: E402
from src.evaluation.metrics import classification_metrics  # noqa: E402
from src.evaluation.thresholds import reliability_table, threshold_sweep  # noqa: E402

DPI = 200


def _label(model: str) -> str:
    return MODEL_LABELS.get(model, model)


def _save(figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.tight_layout()
    figure.savefig(path.with_suffix(".png"), dpi=DPI)
    figure.savefig(path.with_suffix(".svg"))
    plt.close(figure)


def plot_roc_pr(run: RunResults, models: Sequence[str], split: str, path: Path) -> None:
    figure, (roc_axis, pr_axis) = plt.subplots(1, 2, figsize=(11, 4.8))
    for model in models:
        labels, scores = run.split_arrays(split, model)
        fpr, tpr, _ = roc_curve(labels, scores)
        precision, recall, _ = precision_recall_curve(labels, scores)
        roc_axis.plot(fpr, tpr, label=_label(model))
        pr_axis.plot(recall, precision, label=_label(model))
    roc_axis.plot([0, 1], [0, 1], "k:", linewidth=0.8)
    roc_axis.set(xlabel="False positive rate", ylabel="True positive rate", title=f"ROC ({split})")
    pr_axis.set(xlabel="Recall", ylabel="Precision", title=f"Precision-Recall ({split})", ylim=(0, 1.02))
    roc_axis.legend(fontsize=8, loc="lower right")
    _save(figure, path)


def plot_confusion_matrices(run: RunResults, models: Sequence[str], split: str, path: Path) -> None:
    columns = min(4, len(models))
    rows = int(np.ceil(len(models) / columns))
    figure, axes = plt.subplots(rows, columns, figsize=(3.2 * columns, 3.0 * rows), squeeze=False)
    for axis in axes.ravel():
        axis.axis("off")
    for axis, model in zip(axes.ravel(), models):
        labels, scores = run.split_arrays(split, model)
        m = classification_metrics(labels, scores, run.thresholds[model])
        matrix = np.array([[m["tn"], m["fp"]], [m["fn"], m["tp"]]])
        axis.axis("on")
        axis.imshow(matrix, cmap="Blues")
        for (i, j), value in np.ndenumerate(matrix):
            axis.text(j, i, str(value), ha="center", va="center",
                      color="white" if value > matrix.max() / 2 else "black")
        axis.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["pred 0", "pred 1"], yticklabels=["true 0", "true 1"],
                 title=_label(model))
    _save(figure, path)


def plot_score_histograms(run: RunResults, models: Sequence[str], split: str, path: Path) -> None:
    columns = min(4, len(models))
    rows = int(np.ceil(len(models) / columns))
    figure, axes = plt.subplots(rows, columns, figsize=(3.6 * columns, 2.8 * rows), squeeze=False)
    for axis in axes.ravel():
        axis.axis("off")
    for axis, model in zip(axes.ravel(), models):
        labels, scores = run.split_arrays(split, model)
        axis.axis("on")
        bins = np.linspace(scores.min(), scores.max(), 31)
        axis.hist(scores[labels == 0], bins=bins, alpha=0.6, label="negative", color="tab:blue")
        axis.hist(scores[labels == 1], bins=bins, alpha=0.6, label="positive", color="tab:red")
        axis.axvline(run.thresholds[model], color="k", linestyle="--", linewidth=1)
        axis.set(title=_label(model), xlabel="score")
    axes[0][0].legend(fontsize=7)
    _save(figure, path)


def plot_threshold_sweep(run: RunResults, model: str, split: str, path: Path) -> None:
    labels, scores = run.split_arrays(split, model)
    sweep = threshold_sweep(labels, scores)
    figure, axis = plt.subplots(figsize=(6.4, 4.2))
    for column in ("precision", "recall", "f1"):
        axis.plot(sweep["threshold"], sweep[column], label=column)
    axis.axvline(run.thresholds[model], color="k", linestyle="--", linewidth=1, label="stored threshold")
    axis.set(xlabel="threshold", ylabel="value", title=f"Threshold sweep: {_label(model)} ({split})")
    axis.legend(fontsize=8)
    _save(figure, path)


def plot_calibration(run: RunResults, models: Sequence[str], split: str, path: Path) -> None:
    figure, axis = plt.subplots(figsize=(5, 5))
    axis.plot([0, 1], [0, 1], "k:", label="perfect")
    for model in models:
        labels, scores = run.split_arrays(split, model)
        table = reliability_table(labels, scores)
        axis.plot(table["mean_predicted"], table["observed_rate"], marker="o", label=_label(model))
    axis.set(xlabel="Mean predicted probability", ylabel="Observed positive rate", title=f"Calibration ({split})")
    axis.legend(fontsize=8)
    _save(figure, path)


def plot_correlation(matrix: pd.DataFrame, path: Path) -> None:
    figure, axis = plt.subplots(figsize=(6.4, 5.4))
    image = axis.imshow(matrix.to_numpy(), cmap="coolwarm", vmin=-1, vmax=1)
    names = [_label(name) for name in matrix.columns]
    axis.set(xticks=range(len(names)), yticks=range(len(names)))
    axis.set_xticklabels(names, rotation=45, ha="right", fontsize=8)
    axis.set_yticklabels(names, fontsize=8)
    for (i, j), value in np.ndenumerate(matrix.to_numpy()):
        axis.text(j, i, f"{value:.2f}", ha="center", va="center", fontsize=7)
    figure.colorbar(image, ax=axis, fraction=0.046)
    axis.set_title("Spearman correlation of scores")
    _save(figure, path)


def plot_model_bars(table: pd.DataFrame, metric: str, path: Path) -> None:
    ordered = table.sort_values(metric, ascending=False)
    figure, axis = plt.subplots(figsize=(7.5, 4.2))
    error = None
    low, high = f"{metric}_ci_low", f"{metric}_ci_high"
    if low in ordered and ordered[low].notna().all():
        error = np.vstack([ordered[metric] - ordered[low], ordered[high] - ordered[metric]])
    axis.bar(ordered["label"], ordered[metric], yerr=error, capsize=3, color="tab:blue")
    axis.set(ylabel=metric, ylim=(max(0, ordered[metric].min() - 0.1), 1.02), title=f"{metric} by model")
    axis.tick_params(axis="x", rotation=35)
    _save(figure, path)


def plot_group_bars(table: pd.DataFrame, model: str, by: str, path: Path) -> None:
    subset = table[table["model"] == model].sort_values("correct_rate")
    figure, axis = plt.subplots(figsize=(7.5, 0.45 * len(subset) + 1.8))
    axis.barh(subset[by].astype(str), subset["correct_rate"], color="tab:green")
    axis.set(xlabel="Correct-decision rate", xlim=(0, 1.02), title=f"{_label(model)} by {by}")
    _save(figure, path)


def plot_ablation(summary: pd.DataFrame, fusion: str, path: Path) -> None:
    subset = summary[summary["fusion"] == fusion].sort_values("test_average_precision_mean")
    figure, axis = plt.subplots(figsize=(7.5, 0.4 * len(subset) + 1.8))
    axis.barh(subset["config"], subset["test_average_precision_mean"], xerr=subset["test_average_precision_std"],
              capsize=3, color="tab:purple")
    axis.set(xlabel="Test average precision", title=f"Ablation: {_label(fusion)}",
             xlim=(max(0, subset["test_average_precision_mean"].min() - 0.1), 1.02))
    _save(figure, path)
