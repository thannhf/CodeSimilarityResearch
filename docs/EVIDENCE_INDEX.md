# Evidence Index — Task 2.1.2D Leakage Audit

## File Paths Inspected

| # | File Path | Description |
|---|-----------|-------------|
| 1 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/RESEARCH_SPLIT_POLICY.md` | Authoritative policy document defining all 6 research objectives, split strategies, and acceptance criteria |
| 2 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/RESEARCH_SPLIT_POLICY.json` | Machine-readable policy with verdict "PASS" and all acceptance criteria verified |
| 3 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/UNIFIED_SCHEMA_SPEC.json` | Unified schema spec with compatibility matrix (5 incompatible, 4 partially compatible, 1 compatible dimension) |
| 4 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/UNIFIED_LOADER_CONTRACT.json` | Read-only loader contract with Strategy B separation requirements |
| 5 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/poj104/metadata/source_splits.csv` | POJ-104 split assignments (52,000+ rows: sample_id, problem_id, split, seed, method, duplicate_group_id, split_version, content_sha256) |
| 6 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/poj104/metadata/duplicate_groups.csv` | POJ-104 duplicate groups (5 groups, 10 samples, content_sha256 matching) |
| 7 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/poj104/metadata/samples.csv` | POJ-104 sample registry (sample_id, problem_id, language, source_path, etc.) |
| 8 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/metadata/source_splits.csv` | CodeNet Batch1 split assignments (all 9184 entries: sample_id, split=train) |
| 9 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/metadata/problem_splits.csv` | CodeNet problem splits from pilot version (198 problems with mixed train/val/test assignments) |
| 10 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/metadata/samples.csv` | CodeNet Batch1 sample registry (sample_id, problem_id, filename, language, source_path, file_size, status) |
| 11 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/metadata/variant_registry.csv` | CodeNet variant/original lineage (variant_id -> original_sample_id + problem_id + transformation + source_sha256 + variant_sha256) |
| 12 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/pairs/metadata/positive_pairs.csv` | CodeNet positive pairs (11 pairs: pair_id, sample_a_id, sample_b_id, label, pair_type, split, source_a_id, source_b_id, problem_a_id, problem_b_id, generation_method, created_seed) |
| 13 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/pairs/metadata/negative_pairs.csv` | CodeNet negative pairs (30 pairs: same schema as positive_pairs, all with cross_problem_sampling) |
| 14 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/pairs/reports/split_report.json` | POJ-104 split summary report (seed=42, ratios 80/10/10, total_groups=51995, duplicate_groups=5, split_counts verified) |
| 15 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/data/processed/codenet_variant_expansion/batch1/reports/BATCH1_FREEZE_RECORD.json` | CodeNet Batch1 freeze record (v1.0, phase 2.0.8, FROZEN, all pairs train-only) |
| 16 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/DATASET_NAMESPACE_IDENTITY.json` | Dataset namespace identity (poj104 / codenet qualification) |
| 17 | `d:/University/NCKH/fullstack/CodeSimilarityResearch/DATASET_COMPATIBILITY_MATRIX.json` | Dataset compatibility matrix (5 incompatible, 4 partially compatible, 1 compatible dimensions) |

## Executed Commands

| Command | Purpose | Result |
|---------|---------|--------|
| `read_files` on all authoritative policy and schema documents | Load and inspect policy, schema, and contract documents | All read with exit code 0 |
| `read_files` on POJ-104 metadata (source_splits.csv, duplicate_groups.csv, samples.csv) | Inspect POJ-104 split assignments, duplicate groups, sample registry | Verified 52,000 samples, 104 problems, 5 duplicate groups |
| `read_files` on CodeNet metadata (samples.csv, source_splits.csv, problem_splits.csv, variant_registry.csv, positive_pairs.csv, negative_pairs.csv) | Inspect CodeNet Batch1 data across all metadata files | Verified 23 samples, 41 pairs, train-only constraint |
| `run_commands` `ls -la` on data directories | Explore directory structure and identify relevant files | Successfully mapped all data partitions |
| `run_commands` `find` to locate CSV and JSON files | Locate all relevant metadata and pair files | Found all 17+ key files |
| `run_commands` `wc -l` to count lines in key files | Verify sample counts (52,000 POJ-104, 9184 CodeNet source_splits, etc.) | Confirmed counts match expected values |
| `run_commands` `head -5` to inspect file headers and first rows | Verify column schemas and data formats | Confirmed all schema fields match expectations |
| `run_commands` `grep` to search for pair-related files | Locate pair metadata files | Found positive_pairs.csv and negative_pairs.csv |
| `run_commands` `cat` to write audit report and results files | Produce deliverable files | All 6 deliverable files created |

## Raw/Summarized Output

### POJ-104 Key Counts
- **Total samples:** 52,000 (50000+ lines in source_splits.csv minus header)
- **Unique problems:** 104 (integers 1-104)
- **Train samples:** 41,600 (80%)
- **Validation samples:** 5,200 (10%)
- **Test samples:** 5,200 (10%)
- **Per-problem distribution:** 400 train / 50 validation / 50 test per problem x 104 problems
- **Duplicate groups:** 5 groups (10 samples total), both samples in each group within same split
- **Sample ID format:** `poj104_{problem_id}_{sequential_number}` — unique across all splits

### CodeNet Batch1 Key Counts
- **Total samples:** 23 (12 original + 11 variants from selection_manifest.csv)
- **Original samples:** 12 (problem IDs: p00040, p00045, p00312, p00899, p01993, p02448, p02525, p02619, p02776, p03107, p03221, +1)
- **Accepted variants:** 11 (11/24 target, ~45.8% acceptance rate)
- **Positive pairs:** 11 (original-variant pairs, label=1, all train split)
- **Negative pairs:** 30 (cross-problem sampling, label=0, all train split)
- **Total pairs:** 41 (all train split)
- **Sample ID format:** `codenet_s{number}` — unique, all in train split
- **Problem ID format:** `p{number}` (e.g., p00040, p02448) — dataset-qualified

### Duplicate Groups (POJ-104)
| Group ID | Sample IDs | content_sha256 |
|----------|-----------|---------------|
| dup_0a985788f0add67d | poj104_26_345, poj104_62_593 | 0a985788f0add67d |
| dup_2aca94e901b479ae | poj104_26_448, poj104_62_157 | 2aca94e901b479ae |
| dup_7e08901e9e332306 | poj104_26_413, poj104_62_70 | 7e08901e9e332306 |
| dup_964d658803ed1e4b | poj104_26_459, poj104_62_1 | 964d658803ed1e4b |
| dup_aabc9ea61bbeb2e2 | poj104_26_607, poj104_62_202 | aabc9ea61bbeb2e2 |

### Positive Pairs (CodeNet Batch1) — Sample
| pair_id | sample_a_id | sample_b_id | label | pair_type | split | problem_a_id | problem_b_id |
|---------|------------|------------|-------|-----------|-------|-------------|-------------|
| pair_1d4a56b0 | codenet_s551934034 | codenet_s551934034_v001 | 1 | positive | train | p00040 | p00040 |
| pair_359a46e2 | codenet_s970192396 | codenet_s970192396_v001 | 1 | positive | train | p02448 | p02448 |
| pair_377c334e | codenet_s080797756 | codenet_s080797756_v001 | 1 | positive | train | p00312 | p00312 |

### Negative Pairs (CodeNet Batch1) — Pattern
- All 30 negative pairs use `cross_problem_sampling` generation method
- All have different `problem_a_id` and `problem_b_id`
- All have split=train
- All have label=0
- Example: pair connecting p00040 and p02776 (different problems, same train split)

### Split Consistency Verification

**POJ-104:**
- split_report.json confirms: train=41600, validation=5200, test=5200
