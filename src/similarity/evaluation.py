from collections import Counter
import random

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, confusion_matrix, precision_recall_curve, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.data.frozen_pairs import FrozenPairs, sha256
from src.data.pair_models import PairSplit


def split_fusion_training(dataset: FrozenPairs, seed: int) -> tuple[list[int], list[int]]:
    """Reserve training problems for fusion so the encoder never trains on its inputs."""
    train = [(index, pair) for index, pair in enumerate(dataset.pairs) if pair.split == PairSplit.TRAIN]
    group = {problem: problem for _, pair in train for problem in (pair.problem_a_id, pair.problem_b_id)}

    def root(problem: str) -> str:
        while group[problem] != problem:
            group[problem] = group[group[problem]]
            problem = group[problem]
        return problem

    by_hash: dict[str, str] = {}
    for sample_id in sorted({sample_id for _, pair in train for sample_id in pair.canonical_key}):
        source = dataset.sources[sample_id]
        digest = sha256(source.text.encode("utf-8"))
        first = by_hash.setdefault(digest, source.problem_id)
        group[root(source.problem_id)] = root(first)

    problems = sorted({root(problem) for problem in group})
    if len(problems) < 4:
        raise ValueError("Full training needs at least four distinct training problem groups")
    grouped = [(index, root(pair.problem_a_id), root(pair.problem_b_id), pair.label) for index, pair in train]
    rng = random.Random(seed)
    holdout_size = max(2, round(len(problems) / 4))
    for _ in range(128):
        held_out = set(rng.sample(problems, holdout_size))
        encoder, fusion = [], []
        labels_encoder, labels_fusion = set(), set()
        for index, left, right, label in grouped:
            if left in held_out and right in held_out:
                fusion.append(index)
                labels_fusion.add(label)
            elif left not in held_out and right not in held_out:
                encoder.append(index)
                labels_encoder.add(label)
        if labels_encoder == labels_fusion == {0, 1}:
            return encoder, fusion
    raise ValueError("Could not partition training problems with both labels for encoder and fusion")


def fit_fusion(features: np.ndarray, labels: np.ndarray, seed: int) -> dict:
    models = {
        "logistic_regression": make_pipeline(
            StandardScaler(), LogisticRegression(solver="liblinear", random_state=seed),
        ),
        "gradient_boosting": GradientBoostingClassifier(random_state=seed),
    }
    for model in models.values():
        model.fit(features, labels)
    return models


def _metrics(labels: np.ndarray, scores: np.ndarray, threshold: float) -> dict:
    tn, fp, fn, tp = map(int, confusion_matrix(labels, scores >= threshold, labels=[0, 1]).ravel())
    return {
        "count": len(labels), "accuracy": (tn + tp) / len(labels),
        "precision": tp / (tp + fp) if tp + fp else 0.0, "recall": tp / (tp + fn),
        "f1": 2 * tp / (2 * tp + fp + fn), "roc_auc": float(roc_auc_score(labels, scores)),
        "average_precision": float(average_precision_score(labels, scores)),
        "tn": tn, "fp": fp, "fn": fn, "tp": tp,
    }


def evaluate(labels: np.ndarray, scores: np.ndarray, validation: list[int], test: list[int]) -> dict:
    if not np.isfinite(scores).all():
        raise ValueError("Model scores must be finite")
    precision, recall, thresholds = precision_recall_curve(labels[validation], scores[validation])
    numerator = 2 * precision[:-1] * recall[:-1]
    denominator = precision[:-1] + recall[:-1]
    f1 = np.divide(numerator, denominator, out=np.zeros_like(numerator), where=denominator != 0)
    # Thresholds are ascending. On ties prefer the stricter threshold.
    best = np.flatnonzero(np.isclose(f1, f1.max(), rtol=0, atol=1e-12))[-1]
    threshold = float(thresholds[best])
    return {
        "threshold": threshold,
        "validation": _metrics(labels[validation], scores[validation], threshold),
        "test": _metrics(labels[test], scores[test], threshold),
    }


def summarize_errors(errors: list[dict]) -> dict:
    breakdown = Counter(
        (row["split"], row["model"], row["error"], row["generation_method"], row["ast_parse_error"])
        for row in errors
    )
    return {
        "count": len(errors),
        "breakdown": [
            {
                "split": split, "model": model, "error": error, "generation_method": method,
                "ast_parse_error": parse_error, "count": count,
            }
            for (split, model, error, method, parse_error), count in sorted(breakdown.items())
        ],
    }
