"""Synthetic Phase II output for developing and testing Phase III before real results exist.

The scores imitate the expected behaviour (lexical scores drop on strong transformations, embeddings
are compressed before fine-tuning). They say nothing about the real models.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from src.data.frozen_pairs import write_csv, write_json
from src.evaluation.loading import BASE_COLUMNS
from src.similarity.evaluation import evaluate, fit_fusion

DIFFICULTY = {
    "whitespace_normalization": 0.02, "comment_removal": 0.05, "dead_code_insertion": 0.25,
    "identifier_rename": 0.35, "statement_reorder": 0.5,
}
FUSION_INPUTS = ("token_jaccard", "winnowing", "gst", "ast_similarity", "finetuned_cosine")


def _split_for(problem: int, problems: int) -> str:
    share = problem / problems
    return "train" if share < 0.6 else "validation" if share < 0.8 else "test"


def _scores(rng: np.random.Generator, label: int, method: str) -> dict[str, float]:
    if label:
        d = DIFFICULTY[method]
        lexical = 1 - d + rng.normal(0, 0.06, 3)
        ast = 1 - 0.6 * d + rng.normal(0, 0.06)
        pretrained, tuned = 0.93 - 0.1 * d + rng.normal(0, 0.03), 0.9 - 0.3 * d + rng.normal(0, 0.07)
    else:
        hard = rng.random() < 0.1
        lexical = rng.normal(0.55 if hard else 0.25, 0.12, 3)
        ast = rng.normal(0.65 if hard else 0.45, 0.12)
        pretrained, tuned = rng.normal(0.85 if hard else 0.8, 0.06), rng.normal(0.5 if hard else 0.15, 0.2)
    return {
        "token_jaccard": lexical[0], "winnowing": lexical[1], "gst": lexical[2], "ast_similarity": ast,
        "pretrained_cosine": pretrained, "finetuned_cosine": tuned,
    }


def make_demo_run(output: Path, dataset: Path | None = None, *, seed: int = 7, problems: int = 40,
                  pairs_per_class: int = 8, mode: str = "full") -> Path:
    """Write features.csv, metrics.json and training_partition.csv (plus pair_index.csv for `dataset`)."""
    rng = np.random.default_rng(seed)
    methods = list(DIFFICULTY)
    train_problems = [p for p in range(problems) if _split_for(p, problems) == "train"]
    fusion_problems = set(train_problems[len(train_problems) * 3 // 4:])
    rows, roles = [], []
    for problem in range(problems):
        split = _split_for(problem, problems)
        peers = [p for p in range(problems) if p != problem and _split_for(p, problems) == split
                 and ((p in fusion_problems) == (problem in fusion_problems))]
        for index in range(pairs_per_class):
            for label in (1, 0):
                other = problem if label else int(rng.choice(peers))
                method = methods[index % len(methods)] if label else "cross_problem_sampling"
                parse_error = bool(rng.random() < 0.03)
                scores = _scores(rng, label, methods[index % len(methods)])
                if parse_error:
                    scores["ast_similarity"] = 0.0
                pair_id = f"pair_{len(rows):05d}"
                rows.append({
                    "pair_id": pair_id, "sample_a_id": f"s{problem}_{index}", "sample_b_id": f"s{other}_{index}",
                    "split": split, "label": label, "generation_method": method, "ast_parse_error": parse_error,
                    **scores, "problem_a_id": str(problem), "problem_b_id": str(other),
                    "pair_type": "positive" if label else "negative",
                })
                if split == "train":
                    both_fusion = problem in fusion_problems and other in fusion_problems
                    roles.append({"pair_id": pair_id, "role": "fusion" if both_fusion else "encoder"})
    frame = pd.DataFrame(rows)
    names = ["token_jaccard", "winnowing", "gst", "ast_similarity"]
    if mode != "traditional":
        names.append("pretrained_cosine")
    if mode == "full":
        names.append("finetuned_cosine")
    labels = frame["label"].to_numpy(dtype=int)
    if mode == "full":
        reserved = frame["pair_id"].isin({r["pair_id"] for r in roles if r["role"] == "fusion"}).to_numpy()
        matrix = frame[list(FUSION_INPUTS)].to_numpy(dtype=float)
        for name, model in fit_fusion(matrix[reserved], labels[reserved], seed).items():
            frame[name] = model.predict_proba(matrix)[:, 1]
            names.append(name)
    validation = np.flatnonzero(frame["split"] == "validation")
    test = np.flatnonzero(frame["split"] == "test")
    metrics = {name: evaluate(labels, frame[name].to_numpy(dtype=float), validation, test) for name in names}
    fusion = [n for n in names if n in ("logistic_regression", "gradient_boosting")]
    best = lambda pool: max(pool, key=lambda n: (metrics[n]["validation"]["average_precision"], metrics[n]["validation"]["f1"]))
    baselines = [n for n in names if n not in fusion and n != "finetuned_cosine"]
    write_csv(output / "features.csv", (*BASE_COLUMNS, *names), frame[[*BASE_COLUMNS, *names]].to_dict("records"))
    write_json(output / "metrics.json", {
        "mode": mode, "seed": seed, "metrics": metrics, "best_baseline": best(baselines),
        "selected_fusion": best(fusion) if fusion else None,
    })
    if mode == "full":
        write_csv(output / "training_partition.csv", ("pair_id", "role"), roles)
    if dataset is not None:
        write_csv(dataset / "pair_index.csv", ("pair_id", "problem_a_id", "problem_b_id", "pair_type"),
                  frame[["pair_id", "problem_a_id", "problem_b_id", "pair_type"]].to_dict("records"))
    return output


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Directory for the synthetic run")
    parser.add_argument("--dataset", type=Path, help="Directory that receives a matching pair_index.csv")
    parser.add_argument("--mode", choices=("traditional", "pretrained", "full"), default="full")
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    make_demo_run(args.output, args.dataset, seed=args.seed, mode=args.mode)
    print(f"Wrote synthetic {args.mode} run to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
