"""III.7: feature-group and leave-one-out ablations of the fusion model."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.evaluation.loading import (
    LEXICAL_FEATURES, RunResults, STRUCTURAL_FEATURES,
)
from src.similarity.evaluation import evaluate, fit_fusion

FUSION_NAMES = {"logistic_regression": "LR", "gradient_boosting": "GB"}


def embedding_input(run: RunResults) -> str | None:
    """Phase II fuses the fine-tuned cosine. Fall back to the frozen one for pretrained-only runs."""
    for name in ("finetuned_cosine", "pretrained_cosine"):
        if name in run.models:
            return name
    return None


def ablation_configs(run: RunResults) -> dict[str, tuple[str, ...]]:
    lexical = tuple(name for name in LEXICAL_FEATURES if name in run.models)
    structural = tuple(name for name in STRUCTURAL_FEATURES if name in run.models)
    embedding = (embedding_input(run),) if embedding_input(run) else ()
    full = (*lexical, *structural, *embedding)
    configs = {"full": full}
    groups = {"lexical_only": lexical, "ast_only": structural, "embedding_only": embedding,
              "lexical+ast": (*lexical, *structural), "lexical+embedding": (*lexical, *embedding),
              "ast+embedding": (*structural, *embedding)}
    configs.update({name: features for name, features in groups.items() if features and features != full})
    configs.update({f"without_{name}": tuple(f for f in full if f != name) for name in full if len(full) > 1})
    return configs


def training_rows(run: RunResults) -> tuple[np.ndarray, str]:
    """Rows Phase II reserved for fusion training; otherwise every train pair."""
    features = run.features
    if run.partition is not None:
        reserved = set(run.partition.loc[run.partition["role"] == "fusion", "pair_id"])
        mask = features["pair_id"].isin(reserved).to_numpy()
        if mask.any():
            return np.flatnonzero(mask), "fusion_partition"
    return np.flatnonzero((features["split"] == "train").to_numpy()), "train_split"


def run_ablation(run: RunResults, seeds: int = 5, base_seed: int = 42) -> pd.DataFrame:
    features = run.features
    labels = features["label"].to_numpy(dtype=int)
    train, source = training_rows(run)
    if len(np.unique(labels[train])) < 2:
        raise ValueError("Ablation training rows must contain both labels")
    validation = np.flatnonzero((features["split"] == "validation").to_numpy())
    test = np.flatnonzero((features["split"] == "test").to_numpy())
    rows = []
    for config, columns in ablation_configs(run).items():
        matrix = features[list(columns)].to_numpy(dtype=float)
        for seed in range(base_seed, base_seed + seeds):
            for model_name, model in fit_fusion(matrix[train], labels[train], seed).items():
                result = evaluate(labels, model.predict_proba(matrix)[:, 1], validation, test)
                rows.append({
                    "run": run.name, "config": config, "features": "+".join(columns), "fusion": model_name,
                    "seed": seed, "training_rows": source, "threshold": result["threshold"],
                    **{f"test_{k}": result["test"][k] for k in ("average_precision", "roc_auc", "f1", "precision", "recall")},
                    "validation_average_precision": result["validation"]["average_precision"],
                })
    return pd.DataFrame(rows)


def summarize_ablation(runs: pd.DataFrame) -> pd.DataFrame:
    """Mean and standard deviation across seeds, plus the change versus the full feature set."""
    metrics = ["test_average_precision", "test_roc_auc", "test_f1"]
    grouped = runs.groupby(["run", "fusion", "config", "features"], sort=False)[metrics]
    summary = grouped.mean().add_suffix("_mean").join(grouped.std(ddof=0).add_suffix("_std")).reset_index()
    full = summary[summary["config"] == "full"].set_index(["run", "fusion"])
    for metric in metrics:
        base = summary.set_index(["run", "fusion"]).index.map(full[f"{metric}_mean"])
        summary[f"{metric}_delta_vs_full"] = summary[f"{metric}_mean"] - np.asarray(base, dtype=float)
    return summary
