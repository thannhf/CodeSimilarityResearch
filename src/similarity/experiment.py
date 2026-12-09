"""Run the Phase II benchmark and train the contrastive and fusion models."""

import argparse
from dataclasses import replace
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import sys

import joblib
import numpy as np

from src.data.frozen_pairs import FrozenPairs, load_snapshot, staged_run, write_csv, write_json
from src.data.pair_models import PairSplit
from src.similarity.evaluation import evaluate, fit_fusion, split_fusion_training, summarize_errors
from src.similarity.traditional import CppFeatureExtractor, FEATURE_NAMES, traditional_scores


def _embedding_scores(args, dataset: FrozenPairs, stage: Path, validation: list[int]) -> tuple[dict, dict, list[int]]:
    try:
        import torch

        from src.similarity.embedding import CodeEncoder, EncoderConfig, PRETRAINED_MODELS, tune_encoder
    except ImportError as error:
        raise RuntimeError("Install requirements-phase2.txt for embedding and fine-tuning") from error

    device = "cuda" if args.device == "auto" and torch.cuda.is_available() else args.device
    if device == "auto":
        device = "cpu"
    if device == "cuda" and not torch.cuda.is_available():
        raise ValueError("CUDA was requested but is unavailable")
    if args.cpu_threads is not None:
        torch.set_num_threads(args.cpu_threads)
    if device == "cuda":
        torch.backends.cudnn.benchmark = False
        torch.backends.cudnn.deterministic = True

    encoder_indices, fusion_indices = [], []
    if args.mode == "full":
        encoder_indices, fusion_indices = split_fusion_training(dataset, args.seed)
    config = EncoderConfig(
        args.encoder, args.encoder_source or PRETRAINED_MODELS[args.encoder], args.revision, args.max_length, device,
    )
    torch.manual_seed(args.seed)
    frozen = CodeEncoder(config)
    config = replace(config, revision=frozen.revision)
    baseline = frozen.scores(dataset, args.embedding_batch_size)
    del frozen
    scores = {"pretrained_cosine": baseline}
    details = {
        "family": config.family, "model": config.source, "revision": config.revision, "device": config.device,
        "max_length": config.max_length, "embedding_batch_size": args.embedding_batch_size,
        "torch_version": torch.__version__, "transformers_version": version("transformers"),
    }

    if args.mode == "full":
        checkpoint = stage / "encoder"
        write_json(stage / "training_history.json", tune_encoder(
            config, dataset, [dataset.pairs[index] for index in encoder_indices],
            [dataset.pairs[index] for index in validation], output=checkpoint, epochs=args.epochs, seed=args.seed,
            learning_rates=args.learning_rates, margins=args.margins, batch_sizes=args.batch_sizes,
        ))
        tuned = CodeEncoder(config, checkpoint=checkpoint)
        scores["finetuned_cosine"] = tuned.scores(dataset, args.embedding_batch_size)

        index_to_role = {index: "encoder" for index in encoder_indices}
        index_to_role.update({index: "fusion" for index in fusion_indices})
        write_csv(stage / "training_partition.csv", ("pair_id", "role"), (
            {"pair_id": pair.pair_id, "role": index_to_role.get(index, "excluded_cross_group")}
            for index, pair in enumerate(dataset.pairs) if pair.split == PairSplit.TRAIN
        ))
        details.update({
            "encoder_training_pairs": len(encoder_indices), "fusion_training_pairs": len(fusion_indices),
            "excluded_train_pairs": sum(pair.split == PairSplit.TRAIN for pair in dataset.pairs) - len(index_to_role),
        })
    return scores, details, fusion_indices


def _best_model(metrics: dict, names) -> str:
    return max(names, key=lambda name: (
        metrics[name]["validation"]["average_precision"], metrics[name]["validation"]["f1"],
    ))


def run_experiment(args) -> dict:
    started_at = datetime.now(timezone.utc).isoformat()
    dataset = load_snapshot(args.dataset)
    pairs = dataset.pairs
    labels = np.array([pair.label for pair in pairs], dtype=int)
    validation = [index for index, pair in enumerate(pairs) if pair.split == PairSplit.VALIDATION]
    test = [index for index, pair in enumerate(pairs) if pair.split == PairSplit.TEST]

    with staged_run(args.output) as stage:
        extractor = CppFeatureExtractor()
        endpoints = {sample_id for pair in pairs for sample_id in pair.canonical_key}
        extracted = {}
        by_text = {}
        for sample_id in sorted(endpoints):
            text = dataset.sources[sample_id].text
            if text not in by_text:
                by_text[text] = extractor.extract(text)
            extracted[sample_id] = by_text[text]
        lexical = np.asarray([
            traditional_scores(extracted[pair.sample_a_id], extracted[pair.sample_b_id]) for pair in pairs
        ], dtype=float)
        scores = dict(zip(FEATURE_NAMES, lexical.T, strict=True))
        features = list(FEATURE_NAMES)
        embedding_details = None
        fusion_models = {}
        if args.mode != "traditional":
            embeddings, embedding_details, fusion_indices = _embedding_scores(args, dataset, stage, validation)
            scores.update(embeddings)
            features.extend(embeddings)
        if args.mode == "full":
            features.remove("pretrained_cosine")
            matrix = np.column_stack([scores[name] for name in features])
            fusion_models = fit_fusion(matrix[fusion_indices], labels[fusion_indices], args.seed)
            for name, model in fusion_models.items():
                scores[name] = model.predict_proba(matrix)[:, 1]

        metrics = {name: evaluate(labels, values, validation, test) for name, values in scores.items()}
        best_traditional = _best_model(metrics, FEATURE_NAMES)
        chosen_fusion = _best_model(metrics, fusion_models) if fusion_models else None
        best_baseline = _best_model(metrics, (*FEATURE_NAMES, "pretrained_cosine")) if embedding_details else best_traditional
        comparison = {}
        if chosen_fusion is not None:
            comparison = {
                "fusion_vs_best_baseline": (chosen_fusion, best_baseline),
                "finetuned_vs_pretrained": ("finetuned_cosine", "pretrained_cosine"),
            }
            estimator = fusion_models[chosen_fusion]
            if chosen_fusion == "logistic_regression":
                importance = estimator[-1].coef_[0]
            else:
                importance = estimator.feature_importances_
            joblib.dump({
                "name": chosen_fusion, "estimator": estimator, "features": features,
                "threshold": metrics[chosen_fusion]["threshold"], "encoder": embedding_details,
                "dataset_fingerprint": dataset.fingerprint,
            }, stage / "fusion.joblib")
        elif embedding_details:
            comparison = {"pretrained_vs_best_traditional": ("pretrained_cosine", best_traditional)}

        parse_flags = [
            extracted[pair.sample_a_id].parse_error or extracted[pair.sample_b_id].parse_error for pair in pairs
        ]
        base_columns = ("pair_id", "sample_a_id", "sample_b_id", "split", "label", "generation_method", "ast_parse_error")
        error_columns = ("model", "error", "score", "threshold")
        score_names = tuple(scores)
        pair_rows = []
        errors = []
        for index, pair in enumerate(pairs):
            row = {
                "pair_id": pair.pair_id, "sample_a_id": pair.sample_a_id, "sample_b_id": pair.sample_b_id,
                "split": pair.split.value, "label": pair.label, "generation_method": pair.generation_method,
                "ast_parse_error": parse_flags[index],
                **{name: float(values[index]) for name, values in scores.items()},
            }
            pair_rows.append(row)
            if pair.split == PairSplit.TRAIN:
                continue
            for name in scores:
                score, threshold = row[name], metrics[name]["threshold"]
                prediction = int(score >= threshold)
                if prediction != pair.label:
                    errors.append({
                        **row, "model": name, "error": "false_positive" if prediction else "false_negative",
                        "score": score, "threshold": threshold,
                    })
        errors.sort(key=lambda row: (row["split"], row["model"], -abs(row["score"] - row["threshold"]), row["pair_id"]))
        write_csv(stage / "features.csv", (*base_columns, *score_names), pair_rows)
        write_csv(stage / "errors.csv", (*base_columns, *error_columns, *score_names), errors)
        write_json(stage / "error_summary.json", summarize_errors(errors))

        report = {
            "mode": args.mode, "seed": args.seed, "dataset_fingerprint": dataset.fingerprint,
            "started_at": started_at, "finished_at": datetime.now(timezone.utc).isoformat(),
            "versions": {"python": sys.version.split()[0], **{
                library: version(library) for library in ("numpy", "scikit-learn", "tree-sitter", "tree-sitter-cpp")
            }},
            "selection": {"threshold": "validation F1", "model": "validation average precision, then F1"},
            "ast_parse_error_samples": sum(extracted[key].parse_error for key in endpoints),
            "embedding": embedding_details, "metrics": metrics, "best_traditional": best_traditional,
            "best_baseline": best_baseline, "selected_fusion": chosen_fusion,
            "average_precision_deltas": {
                name: {
                    "model": candidate, "baseline": baseline,
                    **{fold: metrics[candidate][fold]["average_precision"] - metrics[baseline][fold]["average_precision"]
                       for fold in ("validation", "test")},
                }
                for name, (candidate, baseline) in comparison.items()
            },
        }
        if chosen_fusion:
            report["fusion_features"] = dict(zip(features, map(float, importance), strict=True))
        write_json(stage / "metrics.json", report)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, required=True, help="Frozen Phase I run directory")
    parser.add_argument("--output", type=Path, required=True, help="New directory for Phase II results")
    parser.add_argument("--mode", choices=("traditional", "pretrained", "full"), default="full")
    parser.add_argument("--encoder", choices=("codebert", "unixcoder"), default="codebert")
    parser.add_argument("--encoder-source", help="Use a local directory with the chosen encoder family")
    parser.add_argument("--revision", help="Pin the remote pretrained checkpoint revision")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--cpu-threads", type=int)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--max-length", type=int, default=256)
    parser.add_argument("--embedding-batch-size", type=int, default=16)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--learning-rates", type=float, nargs="+", default=[2e-5, 5e-5])
    parser.add_argument("--margins", type=float, nargs="+", default=[0.2, 0.4])
    parser.add_argument("--batch-sizes", type=int, nargs="+", default=[8, 16])
    args = parser.parse_args()
    if not 0 <= args.seed < 2**32:
        parser.error("--seed must be in [0, 2**32)")
    if not 5 <= args.max_length <= 512:
        parser.error("--max-length must be between 5 and 512")
    if min(args.epochs, args.embedding_batch_size, *args.batch_sizes) < 1:
        parser.error("Epochs and batch sizes must be positive")
    if args.cpu_threads is not None and args.cpu_threads < 1:
        parser.error("--cpu-threads must be positive")
    if any(not np.isfinite(rate) or rate <= 0 for rate in args.learning_rates):
        parser.error("Learning rates must be positive and finite")
    if any(not -1.0 <= margin < 1.0 for margin in args.margins):
        parser.error("Margins must be in [-1, 1)")
    if args.encoder_source and not Path(args.encoder_source).is_dir():
        parser.error("--encoder-source must name an existing local directory")

    try:
        report = run_experiment(args)
    except (OSError, ValueError, RuntimeError, KeyError) as error:
        parser.exit(1, f"Phase II failed: {error}\n")
    print(f"Wrote {args.mode} results to {args.output}")
    print(f"Selected model: {report['selected_fusion'] or report['best_baseline']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
