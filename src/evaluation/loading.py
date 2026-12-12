"""Load and validate Phase II result directories for Phase III analysis."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path

import numpy as np
import pandas as pd

from src.similarity.evaluation import evaluate

BASE_COLUMNS = (
    "pair_id", "sample_a_id", "sample_b_id", "split", "label", "generation_method", "ast_parse_error",
)
LEXICAL_FEATURES = ("token_jaccard", "winnowing", "gst")
STRUCTURAL_FEATURES = ("ast_similarity",)
EMBEDDING_MODELS = ("pretrained_cosine", "finetuned_cosine")
FUSION_MODELS = ("logistic_regression", "gradient_boosting")
KNOWN_MODELS = (*LEXICAL_FEATURES, *STRUCTURAL_FEATURES, *EMBEDDING_MODELS, *FUSION_MODELS)
SPLITS = ("train", "validation", "test")
PROBLEM_COLUMNS = ("problem_a_id", "problem_b_id", "pair_type")

MODEL_LABELS = {
    "token_jaccard": "Token Jaccard", "winnowing": "Winnowing", "gst": "GST", "ast_similarity": "AST",
    "pretrained_cosine": "Pretrained cosine", "finetuned_cosine": "Fine-tuned cosine",
    "logistic_regression": "Fusion (LR)", "gradient_boosting": "Fusion (GB)",
}


@dataclass
class RunResults:
    """One Phase II output directory: per-pair scores plus the thresholds Phase II selected."""

    name: str
    path: Path
    features: pd.DataFrame
    models: tuple[str, ...]
    thresholds: dict[str, float]
    report: dict
    partition: pd.DataFrame | None

    def split_frame(self, split: str) -> pd.DataFrame:
        return self.features[self.features["split"] == split]

    def split_arrays(self, split: str, model: str) -> tuple[np.ndarray, np.ndarray]:
        frame = self.split_frame(split)
        return frame["label"].to_numpy(dtype=int), frame[model].to_numpy(dtype=float)

    @property
    def has_problems(self) -> bool:
        return "problem_a_id" in self.features.columns

    def cluster_ids(self, split: str) -> np.ndarray | None:
        """Problem ids used to resample correlated pairs together when the dataset index is attached."""
        if not self.has_problems:
            return None
        return self.split_frame(split)["problem_a_id"].to_numpy(dtype=str)

    def selected_model(self) -> str:
        """Phase II's selected model, or the best validation average precision when it is unrecorded."""
        for key in ("selected_fusion", "best_baseline"):
            if self.report.get(key) in self.models:
                return self.report[key]
        validation = self.split_frame("validation")
        from sklearn.metrics import average_precision_score
        return max(self.models, key=lambda name: average_precision_score(validation["label"], validation[name]))

    def fusion_models(self) -> tuple[str, ...]:
        return tuple(name for name in FUSION_MODELS if name in self.models)

    def branch_models(self) -> tuple[str, ...]:
        return tuple(name for name in self.models if name not in FUSION_MODELS)


def _order_models(columns: list[str]) -> tuple[str, ...]:
    known = [name for name in KNOWN_MODELS if name in columns]
    extra = [name for name in columns if name not in BASE_COLUMNS and name not in KNOWN_MODELS
             and name not in PROBLEM_COLUMNS]
    return (*known, *extra)


def _read_features(path: Path) -> pd.DataFrame:
    # round_trip parsing keeps scores bit-identical to Phase II; a threshold equals one of the scores,
    # so a one-ulp difference would flip that pair's decision.
    features = pd.read_csv(path, dtype={"pair_id": str, "sample_a_id": str, "sample_b_id": str},
                           float_precision="round_trip")
    missing = [column for column in BASE_COLUMNS if column not in features.columns]
    if missing:
        raise ValueError(f"{path} is missing columns: {', '.join(missing)}")
    if features["pair_id"].duplicated().any():
        raise ValueError(f"{path} contains duplicate pair_id values")
    if not set(features["split"]) <= set(SPLITS):
        raise ValueError(f"{path} contains unknown splits: {sorted(set(features['split']) - set(SPLITS))}")
    if not set(features["label"]) <= {0, 1}:
        raise ValueError(f"{path} labels must be 0 or 1")
    features["ast_parse_error"] = features["ast_parse_error"].map(lambda value: str(value).lower() == "true")
    return features


def _thresholds(features: pd.DataFrame, models: tuple[str, ...], report: dict) -> dict[str, float]:
    recorded = {name: float(entry["threshold"]) for name, entry in report.get("metrics", {}).items()}
    labels = features["label"].to_numpy(dtype=int)
    validation = np.flatnonzero(features["split"] == "validation")
    test = np.flatnonzero(features["split"] == "test")
    thresholds = {}
    for name in models:
        # Models missing from metrics.json fall back to the same validation-F1 rule Phase II uses.
        thresholds[name] = recorded.get(name)
        if thresholds[name] is None:
            thresholds[name] = evaluate(labels, features[name].to_numpy(dtype=float), validation, test)["threshold"]
    return thresholds


def load_run(path: Path, name: str | None = None) -> RunResults:
    path = Path(path)
    features = _read_features(path / "features.csv")
    models = _order_models(list(features.columns))
    if not models:
        raise ValueError(f"{path} has no score columns")
    for model in models:
        if not np.isfinite(features[model].to_numpy(dtype=float)).all():
            raise ValueError(f"Model scores must be finite: {model}")
    report_path = path / "metrics.json"
    report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}
    partition_path = path / "training_partition.csv"
    partition = pd.read_csv(partition_path, dtype={"pair_id": str}) if partition_path.exists() else None
    return RunResults(
        name or path.name, path, features, models, _thresholds(features, models, report), report, partition,
    )


def attach_problems(run: RunResults, dataset: Path) -> RunResults:
    """Join problem ids from the frozen dataset's pair_index.csv so results can be grouped by problem."""
    index = pd.read_csv(
        Path(dataset) / "pair_index.csv", usecols=["pair_id", *PROBLEM_COLUMNS],
        dtype={"pair_id": str, "problem_a_id": str, "problem_b_id": str},
    )
    merged = run.features.drop(columns=[c for c in PROBLEM_COLUMNS if c in run.features.columns])
    merged = merged.merge(index, on="pair_id", how="left", validate="one_to_one")
    if merged["problem_a_id"].isna().any():
        raise ValueError("Some pairs in features.csv are missing from the dataset pair_index.csv")
    run.features = merged
    return run
