"""Run the Phase III evaluation over one or more Phase II result directories."""

import argparse
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import sys

import pandas as pd

from src.data.frozen_pairs import sha256, staged_run, write_json
from src.evaluation import analysis, comparison, plots, thresholds
from src.evaluation.ablation import run_ablation, summarize_ablation
from src.evaluation.loading import FUSION_MODELS, RunResults, attach_problems, load_run
from src.evaluation.metrics import evaluation_table
from src.evaluation.report import save_table, to_markdown

LIMITATIONS = (
    "Negatives are solutions to different problems, so they are easier to separate than same-problem "
    "solutions; absolute scores likely overstate performance on real submissions.",
    "Positives are automatic transformations of an original, which only approximates how students disguise code.",
    "Data covers C++ from a single benchmark; generalisation to other languages or sources is untested.",
)


def analyse_run(run: RunResults, output: Path, args) -> dict:
    """Write every per-run table and figure (III.1-III.9) and return headline tables for the summary."""
    tables, figures = output / "tables", output / "figures"
    models, selected = run.models, run.selected_model()
    probabilistic = run.fusion_models()

    # III.1-III.2: metrics on validation and test, with bootstrap intervals.
    results = {split: evaluation_table(run, split, n_boot=args.bootstrap, seed=args.seed)
               for split in ("validation", "test")}
    for split, table in results.items():
        save_table(table, tables, f"{split}_results", f"{run.name}: {split} results")
    plots.plot_roc_pr(run, models, "test", figures / "roc_pr_test")
    plots.plot_confusion_matrices(run, models, "test", figures / "confusion_matrices_test")
    plots.plot_model_bars(results["test"], "average_precision", figures / "test_average_precision")

    # III.3: thresholds.
    strategies = thresholds.strategy_table(run)
    save_table(strategies, tables, "threshold_strategies", f"{run.name}: threshold strategies chosen on validation")
    save_table(thresholds.stability_table(run), tables, "threshold_stability", f"{run.name}: threshold stability")
    plots.plot_threshold_sweep(run, selected, "validation", figures / "threshold_sweep_validation")
    if probabilistic:
        save_table(thresholds.calibration_summary(run), tables, "calibration", f"{run.name}: test Brier score")
        plots.plot_calibration(run, probabilistic, "test", figures / "calibration_test")

    # III.4: score distributions.
    distribution = analysis.distribution_table(run)
    save_table(distribution, tables, "score_distribution", f"{run.name}: score distributions on test")
    correlation = analysis.correlation_table(run)
    save_table(correlation.reset_index(names="model"), tables, "score_correlation", f"{run.name}: score correlation")
    plots.plot_score_histograms(run, models, "test", figures / "score_histograms_test")
    plots.plot_correlation(correlation, figures / "score_correlation")

    # III.5: errors.
    errors = analysis.error_table(run)
    save_table(errors, tables, "errors", f"{run.name}: errors")
    save_table(analysis.cause_summary(errors), tables, "error_causes", f"{run.name}: error causes")
    review = analysis.review_sample(errors, selected, per_type=args.review_sample, seed=args.seed)
    review.to_csv(tables / "error_review_sample.csv", index=False)

    # III.6: by transformation and by problem.
    by_method = analysis.group_table(run, models, "generation_method")
    save_table(by_method, tables, "by_generation_method", f"{run.name}: correct-decision rate by generation method")
    plots.plot_group_bars(by_method, selected, "generation_method", figures / "by_generation_method")
    if run.has_problems:
        by_problem = analysis.problem_table(run, [selected])
        save_table(by_problem, tables, "by_problem", f"{run.name}: results by problem")

    # III.7: ablation.
    ablation_summary = None
    if probabilistic or "finetuned_cosine" in models or "pretrained_cosine" in models:
        ablation_runs = run_ablation(run, seeds=args.seeds, base_seed=args.seed)
        ablation_summary = summarize_ablation(ablation_runs)
        save_table(ablation_runs, tables, "ablation_runs", f"{run.name}: ablation, every seed")
        save_table(ablation_summary, tables, "ablation_summary", f"{run.name}: ablation summary")
        for fusion in FUSION_MODELS:
            if fusion in set(ablation_summary["fusion"]):
                plots.plot_ablation(ablation_summary, fusion, figures / f"ablation_{fusion}")

    # III.8: statistical comparison inside the run.
    compared = comparison.compare_models(run, comparison.default_comparisons(run), n_boot=args.bootstrap, seed=args.seed)
    if len(compared):
        save_table(compared, tables, "model_comparison", f"{run.name}: paired model comparison on test")
    return {"results": results["test"], "strategies": strategies, "ablation": ablation_summary,
            "comparison": compared, "selected": selected, "errors": errors}


def write_summary(path: Path, runs: list[RunResults], per_run: dict, cross: pd.DataFrame | None, provenance: dict) -> None:
    lines = ["# Phase III results summary", "", f"Generated {provenance['finished_at']}.", ""]
    for run in runs:
        data = per_run[run.name]
        columns = ["label", "average_precision", "roc_auc", "f1", "precision", "recall"]
        lines += [f"## Run `{run.name}`", "", f"Selected model: `{data['selected']}`. Test split, thresholds chosen on validation.", "",
                  to_markdown(data["results"][columns]), ""]
        strategies = data["strategies"]
        shown = strategies[strategies["model"] == data["selected"]][
            ["strategy", "threshold", "test_precision", "test_recall", "test_f1", "test_fpr"]]
        lines += ["Threshold strategies for the selected model:", "", to_markdown(shown), ""]
        if data["ablation"] is not None:
            ablation = data["ablation"]
            first = ablation["fusion"].iloc[0]
            subset = ablation[ablation["fusion"] == first][
                ["config", "test_average_precision_mean", "test_average_precision_std", "test_average_precision_delta_vs_full"]]
            lines += [f"Ablation ({first}, mean over seeds):", "", to_markdown(subset), ""]
        if len(data["comparison"]):
            lines += ["Paired comparisons on test:", "", to_markdown(data["comparison"][
                ["label_a", "label_b", "average_precision_delta", "average_precision_delta_low",
                 "average_precision_delta_high", "mcnemar_p"]]), ""]
    if cross is not None:
        lines += ["## Cross-run comparison (test)", "", to_markdown(cross[["run", "label", "average_precision", "roc_auc", "f1"]]), ""]
    lines += ["## Limitations", "", *[f"- {item}" for item in LIMITATIONS], "", "## Provenance", ""]
    lines += [f"- {key}: {value}" for key, value in provenance.items() if key != "inputs"]
    lines += [f"- input `{name}`: sha256 {digest}" for name, digest in provenance["inputs"].items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_phase3(args) -> dict:
    started_at = datetime.now(timezone.utc).isoformat()
    runs = [load_run(path) for path in args.run]
    names = [run.name for run in runs]
    if len(set(names)) != len(names):
        raise ValueError("Result directories must have distinct names")
    if args.dataset:
        runs = [attach_problems(run, args.dataset) for run in runs]
    inputs = {f"{run.name}/{name}": sha256((run.path / name).read_bytes())
              for run in runs for name in ("features.csv", "metrics.json") if (run.path / name).exists()}
    with staged_run(args.output) as stage:
        per_run = {run.name: analyse_run(run, stage / "runs" / run.name, args) for run in runs}
        cross = None
        if len(runs) > 1:
            cross = comparison.cross_run_table(runs, n_boot=args.bootstrap, seed=args.seed)
            save_table(cross, stage / "cross_run", "test_results", "Test results for every run")
        provenance = {
            "finished_at": datetime.now(timezone.utc).isoformat(), "seed": args.seed,
            "bootstrap_resamples": args.bootstrap, "ablation_seeds": args.seeds,
            "problem_clustered_bootstrap": bool(args.dataset), "python": sys.version.split()[0],
            "libraries": ", ".join(f"{name} {version(name)}" for name in ("numpy", "pandas", "scikit-learn", "matplotlib")),
            "inputs": inputs,
        }
        write_summary(stage / "results_summary.md", runs, per_run, cross, provenance)
        write_json(stage / "phase3_manifest.json", {"started_at": started_at, **provenance, "runs": names})
    return provenance


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", type=Path, action="append", required=True,
                        help="Phase II output directory (repeat for several runs, e.g. CodeBERT and UniXcoder)")
    parser.add_argument("--output", type=Path, required=True, help="New directory for Phase III results")
    parser.add_argument("--dataset", type=Path, help="Frozen dataset directory; enables per-problem analysis")
    parser.add_argument("--bootstrap", type=int, default=1000, help="Bootstrap resamples (0 disables intervals)")
    parser.add_argument("--seeds", type=int, default=5, help="Seeds per ablation configuration")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--review-sample", type=int, default=40, help="Errors per type for manual review")
    args = parser.parse_args()
    if args.bootstrap < 0 or args.seeds < 1 or args.review_sample < 1:
        parser.error("--bootstrap must be >= 0; --seeds and --review-sample must be positive")
    try:
        run_phase3(args)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Phase III failed: {error}\n")
    print(f"Wrote Phase III results to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
