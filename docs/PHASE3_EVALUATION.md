# Phase III — Evaluation & Research Analysis

Phase III analyses the output of `src.similarity.experiment` (Phase II). It never retrains the encoder and never selects anything on the test split.

```powershell
python -m src.evaluation.run --run outputs/codebert-01 --run outputs/unixcoder-01 --dataset data/pairs/run-01 --output outputs/phase3-01
```

| Option | Meaning |
| --- | --- |
| `--run DIR` | Phase II output directory. Repeat for several runs; directory names must differ. |
| `--output DIR` | New directory. The run refuses to overwrite an existing one. |
| `--dataset DIR` | Frozen pairs directory. Adds problem ids, so results by problem and a problem-clustered bootstrap. |
| `--bootstrap N` | Bootstrap resamples (default 1000; `0` disables intervals). Dominant cost of the run. |
| `--seeds N` | Seeds per ablation configuration (default 5). Gradient boosting varies by seed; logistic regression does not. |
| `--review-sample N` | Errors per type exported for manual labelling (default 40). |

## Inputs read from each Phase II directory

`features.csv` (required), `metrics.json` (thresholds; recomputed by validation F1 when absent), `training_partition.csv` (selects the fusion training pairs for ablation; falls back to all train pairs). Traditional, pretrained and full runs are all accepted; analyses that need missing models are skipped.

## Outputs

Per run under `runs/<run>/tables` (each as `.csv` and `.tex`) and `runs/<run>/figures` (`.png` and `.svg`), plus `results_summary.md`, `phase3_manifest.json` (settings, library versions, SHA-256 of inputs) and, with several runs, `cross_run/test_results`.

| Checkpoint | Tables | Figures |
| --- | --- | --- |
| III.1 Metrics | `validation_results`, `test_results`: precision, recall, F1, accuracy, MCC, ROC AUC, AP, FPR at recall 0.95, recall at FPR 0.01, 95% bootstrap intervals | `test_average_precision` |
| III.2 Test evaluation | `test_results` at the Phase II thresholds | `roc_pr_test`, `confusion_matrices_test` |
| III.3 Thresholds | `threshold_strategies` (max F1, precision 0.95/0.99, recall 0.95, all chosen on validation), `threshold_stability`, `calibration` (Brier: raw, Platt, isotonic) | `threshold_sweep_validation`, `calibration_test` |
| III.4 Score analysis | `score_distribution` (class means, Cohen's d, histogram overlap), `score_correlation` | `score_histograms_test`, `score_correlation` |
| III.5 Errors | `errors` (recomputed false positives/negatives with the branches that were right), `error_causes`, `error_review_sample` (empty `manual_cause` column to fill in) | |
| III.6 Groups | `by_generation_method`, `by_problem` (needs `--dataset`) | `by_generation_method` |
| III.7 Ablation | `ablation_runs`, `ablation_summary`: feature groups and leave-one-out, mean and std over seeds, change versus the full feature set | `ablation_*` |
| III.8 Comparison | `model_comparison`: paired bootstrap interval for the AP and AUC difference, exact McNemar test; `cross_run/test_results` | |
| III.9 Reporting | `.tex` for every table, `results_summary.md` | all figures |

## Reading the results

- Rank models by average precision and ROC AUC; they do not depend on a threshold. Threshold metrics use the threshold Phase II chose on validation.
- A paired difference whose interval excludes 0 is a real difference at this test-set size; the McNemar p-value tests the thresholded decisions instead of the scores.
- `error_causes` is a first-pass automatic label (`ast_parse_error`, `borderline_score` within 0.05 of the threshold, `all_branches_wrong`, `branches_disagree`, `model_specific_error`). Fill `manual_cause` in `error_review_sample.csv` after reading the code to get the causes to report.
- In the ablation, an embedding-only configuration can match the full model when the labels are easy; treat a gain smaller than the seed standard deviation as no gain.

## Limitations to state in the report

- Negatives are solutions to different problems, so they are easier than same-problem solutions. Absolute scores likely overstate performance on real submissions.
- Positives are automatic transformations of an original.
- The data is C++ from one benchmark.
- Bootstrap intervals cluster by problem only when `--dataset` is given; a negative pair is clustered under its first problem.

## Development without Phase II results

`python -m src.evaluation.demo_data` writes a synthetic run (`--mode traditional|pretrained|full`) and a matching `pair_index.csv`. The tests use it. Its numbers are not results.

Tests: `python -m pytest tests/test_evaluation_components.py tests/test_evaluation_run.py -v`
