# POJ-104 Schema & Source Reconnaissance

**Objective:** Audit read-only structure of POJ-104 dataset.
**Safety:** READ-ONLY. No data modification, no generation CLI, no frozen dataset changes.

---
# 1. Schema Baseline & Metadata Samples

### samples.csv (metadata)
| Field | Type | Description |
|-------|------|-------------|
| `sample_id` | string | Unique sample identifier (`poj104_{split}_{nr}`, e.g. `poj104_1_1001`) |
| `problem_id` | integer | POJ problem number (1-104) |
| `filename` | string | File name (e.g. `1001.txt`) |
| `language` | programming language (`cpp` predominantly) |
| `source_path` | string | Relative path within dataset (`source/{problem}/{filename}`, e.g. `source/1/1001.txt`) |
| `original_path` | string | Original path reference (`ProgramData/{problem}/{filename}`) |
| `file_size_bytes` | integer | File size in bytes |
| `status` | string | Processing status (`success`) |

**Evidence:** `d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\poj104\metadata\samples.csv`

### source_splits.csv (split assignment)
| Field | Type | Description |
|-------|------|-------------|
| `sample_id` | string | Links to `samples.csv` `sample_id` |
| `problem_id` | integer | Problem number |
| `split` | string | Train/validation/test assignment |
| `seed` | integer | Random seed used (always `42`) |
| `method` | string | Split method (`group_aware_stratified_greedy`) |
| `duplicate_group_id` | string | ID of duplicate group if applicable; empty if unique |
| `split_version` | string | Schema version (`1.0.0`) |
| `content_sha256` | string | SHA-256 hash of source file content |

**Evidence:** `d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\poj104\metadata\source_splits.csv`

# 2. Split Policy

### split_report.json (split policy)
- **Seed:** `42`
- **Ratios:** train=0.8, validation=0.1, test=0.1
- **Total samples:** 52,000
- **Total groups:** 51,995 (5 duplicate groups reduce count by 5)
- **Duplicate groups:** 5
- **Split counts:** train=41,600, validation=5,200, test=5,200
- **Actual ratios:** train=0.8, validation=0.1, test=0.1 (exact)
- **Per-problem allocation:** 400 train / 50 validation / 50 test per problem
- **Source:** `d:\University\NCKH\fullstack\CodeSimilarityResearch\data\pairs\reports\split_report.json`

**Split mapping:** `source_splits.csv` links `sample_id` → `split`; `samples.csv` links `sample_id` → `problem_id` + `language`.

---
# 3. Inventory of Key Fields

| Field | Description | Source |
|-------|-------------|--------|
| `sample_id` | Unique per-sample ID derived from `{problem}_{index}` | `samples.csv` |
| `pair_id` | Not a standalone column; inferred from pair metadata / duplicate groups | `duplicate_groups.csv`, pair reports |
| `problem_id` | POJ problem number (1-104) | `samples.csv`, `source_splits.csv` |
| `source_id` | Not explicitly column; derived from `source_path` + `content_sha256` | `source_splits.csv` |
| `original_sample_id` | Maps to original sample before dedup; seen in duplicate group entries | `duplicate_groups.csv` |
| `language` | Programming language of source file | `samples.csv` |
| `split` | Train/validation/test assignment | `source_splits.csv`, `split_report.json` |
| `label` | Not explicit; `split` serves as implicit labeling | N/A |
| `source_path` | File path within dataset | `samples.csv` |
| `source hash` | `content_sha256` from `source_splits.csv` | `source_splits.csv` |

---
# 4. Missing, Duplicate & Invalid Statistics

| Metric | Value |
|--------|-------|
| **Total rows (samples)** | 52,000 |
| **Total rows (source_splits)** | 52,000 |
| **Missing values** | 0 in core fields (sample_id, problem_id, split, content_sha256 all populated) |
| **Duplicate content groups** | 5 groups (10 files with identical `content_sha256`) |
| **Effective unique samples** | 51,995 |
| **Invalid UTF-8 files** | ~1,200+ flagged in `data_quality_report.json` |
| **Non-code files** | Present in `non_code_review.csv` |
| **Language distribution** | Predominantly `cpp`; other languages sparse |
| **Problem distribution** | 104 problems, ~500 samples each |

**Invalid/Anomalous observations:**
- `invalid_utf8_files` list contains paths under `data/raw/poj104/ProgramData/...` — raw source files not fully integrated into metadata pipeline.
- 5 duplicate groups identified via `content_sha256`, each group contains 2 samples with identical code.

---
# 5. Split Policy & Mapping

## Split Assignment Workflow
1. `samples.csv` provides `sample_id` → `problem_id` + `language`
2. `source_splits.csv` assigns `split` (train/validation/test) per `sample_id` using **group-aware stratified greedy** method with seed 42
3. Stratification ensures each problem has exactly 400 train / 50 validation / 50 test samples
4. Duplicate groups are respected — both samples in a duplicate group receive the same `split` assignment

## Source → Sample → Pair Mapping
```
sample_id (samples.csv)
    ↓
problem_id + source_path
    ↓
content_sha256 (source_splits.csv)
    ↓
duplicate_group_id (if applicable)
    ↓
split (train/val/test) from source_splits.csv or split_report.json
    ↓
pair_id inferred from pair reports in data/pairs/
```

**Per-problem split:** 400 train / 50 validation / 50 test (total 500 per problem × 104 problems = 52,000).

---
# 6. Schema Version, File Path & Evidence

| Item | Value |
|------|-------|
| **Schema version** | `1.0.0` (appears in `split_version` field of `source_splits.csv`) |
| **Schema file** | `d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\poj104\metadata\samples.csv` (header row) |
| **Split policy file** | `d:\University\NCKH\fullstack\CodeSimilarityResearch\data\pairs\reports\split_report.json` |
| **Duplicate groups file** | `d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\poj104\metadata\duplicate_groups.csv` |
| **Data quality report** | `d:\University\NCKH\fullstack\CodeSimilarityResearch\data\metadata\poj104\data_quality_report.json` |
| **Source root** | `d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\poj104` |
| **Metadata root** | `d:\University\NCKH\fullstack\CodeSimilarityResearch\data\processed\poj104\metadata` |

---
# 7. Findings, Ambiguities & Compatibility Risks

## Findings
- **Clean header schema:** `samples.csv` and `source_splits.csv` have consistent, well-defined columns.
- **Exact split ratios:** The 80/10/10 split is exact (not approximate) due to deterministic greedy allocation per problem.
- **Duplicate handling:** 5 duplicate groups properly identified and tracked via `content_sha256`.
- **Seed 42 reproducibility:** Split assignments are fully reproducible given the seed and method.

## Ambiguities
- **`pair_id` not in core metadata:** The `samples.csv` and `source_splits.csv` do not contain a `pair_id` column. Pair identity must be inferred from `content_sha256` matching or from the separate `data/pairs/` directory structure.
- **`original_path` vs `source_id`:** The field `original_path` in `samples.csv` references `ProgramData/` paths, but the conceptual distinction between `original_sample_id` and `source_id` is not explicitly modeled as a column.
- **Non-code files in dataset:** `non_code_review.csv` contains files with code-like content but may include non-problem statements; impact on similarity analysis unclear.

## Compatibility Risks
- **External pipeline expecting `pair_id`:** If downstream systems rely on a `pair_id` field, they will need to derive it from `content_sha256` matches or pair report files.
- **`ProgramData/` vs `source/` path duality:** `original_path` (`ProgramData/`) and `source_path` (`source/`) reference different directory trees. Mixing paths from both roots could cause file-not-found errors.
- **Invalid UTF-8 files:** ~1,200+ files have encoding issues. Systems reading raw files must handle encoding detection or skip these files.
- **Duplicate group awareness:** Models treating each `sample_id` as independent may overcount equivalent code; `content_sha256` dedup logic must be applied upstream.

---
*Reconnaissance performed read-only on POJ-104 dataset. No data was modified, moved, or generated.*