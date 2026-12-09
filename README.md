
# Code Similarity Research

## 1. Project Overview

This project focuses on source code similarity detection
using traditional algorithms, structural analysis, and
pre-trained language models.

## 2. Research Components

- Code preprocessing
- Token-based similarity
- Winnowing
- Greedy String Tiling (GST)
- AST-based similarity analysis
- CodeBERT-based similarity detection
- Model evaluation

## 3. Project Structure

```text
CodeSimilarityResearch/
├── config/
├── data/
├── src/
├── backend/
├── frontend/
├── experiments/
├── tests/
├── docs/
├── scripts/
├── requirements.txt
└── README.md
```

## 4. Environment Setup

Python 3.12.5

Create virtual environment:

```bash
python -m venv .venv
```

Activate on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

## 5. Run Environment Validation

```bash
python scripts/check_environment.py
```

## 6. Run Tests

```bash
python -m pytest tests/ -v
```

## 7. Development Environment

- Python
- VS Code
- Git
- Google Colab (optional for ML experiments)

## 8. Freeze the Phase I dataset

Run the commands from the project root. If you already have the processed sources, `samples.csv`, `source_splits.csv`, and a validated variant registry under `data/processed/poj104`, start at `src.data.freeze_pairs`.

For a fresh run, put the POJ-104 files under `data/raw/poj104/ProgramData/<problem_id>/` and have `clang++` or `g++` available on `PATH` for syntax validation.

```powershell
python -m scripts.run_preprocessing
python -m scripts.generate_metadata
python -m scripts.generate_source_splits
python -m src.data.variant_generation_cli --split all
python -m src.data.freeze_pairs --output data/pairs/run-01
```

Use a new output directory for each freeze. The frozen directory contains `pair_index.csv`, split indexes, source snapshots, validation reports, a config snapshot, and `manifest.json` with SHA-256 hashes. The freeze requires positive and negative pairs in all three splits. Pair generation groups originals by problem and excludes exact duplicates from negative candidates.

For an alternate processed dataset location, pass `--dataset-root` to both commands and set `--variants-root` and `--registry-path` when they differ from the defaults. Variant generation uses exclusive writes, so use a fresh variants directory and registry when regenerating existing variants.

## 9. Run Phase II

Run the traditional benchmarks with the base dependencies. Install `requirements-phase2.txt` for the embedding and training modes.

```powershell
python -m src.similarity.experiment --dataset data/pairs/run-01 --mode traditional --output outputs/traditional-01
python -m pip install -r requirements-phase2.txt
python -m src.similarity.experiment --dataset data/pairs/run-01 --mode full --encoder codebert --output outputs/codebert-01
```

Use `--encoder unixcoder` for the other encoder and `--mode pretrained` to evaluate frozen embeddings without training. The first run downloads the chosen encoder. `--revision` pins the remote checkpoint and `--encoder-source` selects an existing local checkpoint of that family. Devices are selected automatically, with `--device cpu` or `--device cuda` available as overrides. [CodeBERT model card](https://huggingface.co/microsoft/codebert-base) · [UniXcoder model card](https://huggingface.co/microsoft/unixcoder-base)

- **II.1–II.3** `features.csv` contains token Jaccard, Winnowing, Greedy String Tiling, and Tree-sitter C++ AST scores. The embedding modes add cosine scores. `metrics.json` reports ROC AUC, average precision, F1, precision, recall, accuracy, and confusion counts for validation and test.
- **II.4–II.5** The full run tunes a shared encoder with a cosine-margin loss. Set the grid with `--learning-rates`, `--margins`, and `--batch-sizes`. `training_history.json` records every epoch. Checkpoints are ranked by validation loss with a fixed evaluation margin, and `encoder/` contains the best weights and tokenizer.
- **II.6–II.7** Logistic regression and gradient boosting combine the four traditional scores with fine-tuned cosine similarity. Training problems for the encoder and fusion model are held apart. Full runs require at least four training problem groups and both labels in each training subset. `training_partition.csv` records sample pair allocation, and `fusion.joblib` stores the validation-selected classifier, feature order, and threshold.
- **II.8** Classification thresholds are chosen by validation F1. `errors.csv` lists false positives and false negatives with the scores of each branch, while `error_summary.json` groups errors by split, model, transformation, and AST parse status. `metrics.json` records changes in average precision against the relevant baselines on each split.

The benchmark measures how well models recover the Phase I labels. Those labels compare transformed copies to their originals and use cross-problem solutions as negatives.
