# Unified Schema Mapping Documentation

## Objective
Document the mapping between POJ-104 and CodeNet Batch1 datasets and the unified schema designed in UNIFIED_SAMPLE_SCHEMA.md and UNIFIED_PAIR_SCHEMA.md.

## 1. Schema Version
- **Version:** 1.0.0
- **Date:** 2026-12-03
- **Based on:** Evidence from tasks 2.1.0A-2.1.0D reconnaissance reports

## 2. POJ-104 → Unified Sample Schema Mapping

| Unified Field | POJ-104 Source | Mapping Notes |
|-------------|----------------|-------------|
| `sample_id` | `samples.csv` `sample_id` column | Prepend `poj104:` if not already present |
| `dataset_id` | Always `poj104` | Derived from dataset root |
| `problem_id` | `samples.csv` `problem_id` column | Preserve as-is (integer 1-104) |
| `language` | `samples.csv` `language` column | Preserve as-is |
| `source_path` | `samples.csv` `source_path` column | Preserve as-is |
| `source_sha256` | `source_splits.csv` `content_sha256` column | Map to `content_sha256`; `hash_purpose: duplicate-detection` |
| `original_sample_id` | `samples.csv` `original_path` column | Map to `original_path` value; preserve as-is |
| `variant_id` | *Not applicable* | Explicitly set to `null`/`none` |
| `content_sha256` | `source_splits.csv` `content_sha256` column | Map to `content_sha256`; `hash_purpose: duplicate-detection` |
| `split` | `source_splits.csv` `split` column | Preserve as-is |
| `split_source` | `source_splits.csv, seed 42, group-aware stratified greedy` | Preserve provenance |
| `pair_label` | *Not applicable* | Set to `null`/`no_explicit_pair_label` |
| `pair_type` | *Not applicable* | Set to `no_pair_type` |
| `original_path` | `samples.csv` `original_path` column | Preserve as-is |
| `duplicate_group_id` | `duplicate_groups.csv` | Map if applicable; `null` otherwise |
| `split_version` | `source_splits.csv` `split_version` column | Preserve as-is |
| `hash_purpose` | Derived from field origin | Set to `duplicate-detection` |

### Pair Mapping
| Unified Field | POJ-104 Source | Mapping Notes |
|-------------|----------------|-------------|
| `pair_id` | Derived from `content_sha256` duplicate groups | Format: `poj104:dup_{hash}` |
| `pair_type` | `no_pair_type` | Explicit statement of no pair type concept |
| `sample_a_id` | Inferred from `content_sha256` duplicate groups | Two samples in same duplicate group |
| `sample_b_id` | Inferred from `content_sha256` duplicate groups | Two samples in same duplicate group |
| `label` | `null` | Explicitly set to `null`/"no_explicit_pair_label" |
| `dataset_id` | `poj104` | Always POJ-104 |
| `split` | `source_splits.csv` `split` column | Preserve as-is |
| `split_source` | `source_splits.csv, seed 42` | Preserve provenance |
| `pair_metadata` | `null` | No pair metadata concept |
| `hash_purpose` | `duplicate-detection` | From `content_sha256` usage |

## 3. CodeNet Batch1 → Unified Sample Schema Mapping

| Unified Field | CodeNet Batch1 Source | Mapping Notes |
|-------------|----------------------|-------------|
| `sample_id` | `selection_manifest.csv` `sample_id` column | Prepend `codenet:` if not already present |
| `dataset_id` | Always `codenet` |
| `problem_id` | `selection_manifest.csv` `problem_id` column | Preserve as-is (e.g., `p00040`) |
| `language` | `selection_manifest.csv` `language` column | Preserve as-is (e.g., `C`, `CPP`) |
| `source_path` | `selection_manifest.csv` `source_path` column | Preserve as-is |
| `source_sha256` | `variant_registry.csv` `source_sha256` column | Map to `source_sha256`; `hash_purpose: source-integrity` |
| `original_sample_id` | `variant_registry.csv` `original_sample_id` column | Preserve as-is; self-referential for originals |
| `variant_id` | `variant_registry.csv` `variant_id` column | Preserve as-is; `null` for original samples |
| `content_sha256` | `variant_generation_report.json` `content_sha256` field | Map to `content_sha256`; `hash_purpose: variant-integrity` |
| `split` | `positive_pairs.csv` / `negative_pairs.csv` `split` column | Preserve as-is (all `train`) |
| `split_source` | `freeze_record_phase_2.0.8, all pairs in train` | Preserve provenance |
| `pair_label` | `positive_pairs.csv` / `negative_pairs.csv` `label` column | Preserve as-is (0 or 1) |
| `pair_type` | `positive_pairs.csv` / `negative_pairs.csv` `pair_type` column | Preserve as-is (positive or negative) |
| `pair_metadata` | JSON string from `positive_pairs.csv` / `negative_pairs.csv` extra fields | Preserve `generation_method`, `created_seed`, etc. |
| `hash_purpose` | `source-integrity` for `source_sha256`, `variant-integrity` for `variant_sha256` |

## 3. POJ-104 → Unified Pair Schema Mapping

| Unified Field | POJ-104 Source | Mapping Notes |
|-------------|----------------|-------------|
| `pair_id` | Derived from `content_sha256` duplicate groups | Format: `poj104:dup_{hash}` |
| `pair_type` | `no_pair_type` | Explicit statement of no pair type concept |
| `sample_a_id` | Inferred from `content_sha256` duplicate groups | Two samples in same duplicate group |
| `sample_b_id` | Inferred from `content_sha256` duplicate groups | Two samples in same duplicate group |
| `label` | `null` | Explicitly set to `null`/"no_explicit_pair_label" |
| `dataset_id` | `poj104` | Always POJ-104 |
| `split` | `source_splits.csv` `split` column | Preserve as-is |
| `split_source` | `source_splits.csv, seed 42` | Preserve provenance |
| `pair_metadata` | `null` | No pair metadata concept |
| `hash_purpose` | `duplicate-detection` | From `content_sha256` usage |

## 4. CodeNet Batch1 → Unified Pair Schema Mapping
| Unified Field | CodeNet Batch1 Source | Mapping Notes |
|-------------|----------------------|-------------|
| `pair_id` | `pair_{hash}` from `pair_id` column | Preserve as-is |
| `pair_type` | `positive` / `negative` from `pair_type` column | Preserve as-is |
| `sample_a_id` | `sample_a_id` from `positive_pairs.csv` / `negative_pairs.csv` | Preserve as-is |
| `sample_b_id` | `sample_b_id` from `positive_pairs.csv` / `negative_pairs.csv` | Preserve as-is |
| `label` | `label` from `positive_pairs.csv` / `negative_pairs.csv` | Preserve as-is (0 or 1) |
| `dataset_id` | `codenet` | Always CodeNet |
| `split` | `split` from `positive_pairs.csv` / `negative_pairs.csv` | Preserve as-is (all `train`) |
| `split_source` | `freeze_record_phase_2.0.8, all pairs in train` | Preserve provenance |
| `pair_metadata` | JSON string from `positive_pairs.csv` / `negative_pairs.csv` extra fields | Preserve `generation_method`, `created_seed`, etc. |
| `hash_purpose` | `pair-integrity` | From pair-level hash context |

## 5. Original ID → Unified ID Mapping

| POJ-104 Original ID | Unified Sample ID | Unified Pair ID | Notes |
|---------------------|-------------------|-----------------|-------|
| `poj104_1_1001` | `poj104_1_1001` | `poj104:dup_{hash}` | Derived from content_sha256 duplicate groups |
| `poj104_26_345` | `poj104_26_345` | `poj104:dup_{hash}` (same duplicate group) |
| `codenet_s551934034` | `codenet_s551934034` | `pair_1d4a56b0...` | From positive_pairs.csv |

## 6. Hash-Purpose Mapping
| Original Field | Hash Purpose | Dataset | Notes |
|----------------|--------------|---------|-------|
| `content_sha256` (POJ-104) | `duplicate-detection` | POJ-104 | Used for duplicate-group identification |
| `source_sha256` (CodeNet) | `source-integrity` | CodeNet Batch1 | Source file integrity |
| `variant_sha256` (CodeNet) | `variant-integrity` | CodeNet Batch1 | Variant file integrity |
| `pair_id` hash (CodeNet) | `pair-integrity` | CodeNet Batch1 | Pair integrity verification |

## 7. Split Mapping
| Dataset | Split Value | split_source | Notes |
|---------|-------------|-------------|-------|
| POJ-104 | train/validation/test | source_splits.csv, seed 42 | 80/10/10 per problem |
| CodeNet Batch1 | train only | freeze_record_phase_2.0.8, all pairs in train | No val/test splits |

## 8. Dataset-Specific Metadata Preservation

| Field | POJ-104 | CodeNet Batch1 | Preservation Status |
|-------|---------|----------------|-----------------|
| `original_path` | ProgramData/{problem}/{filename} | N/A | Preserved i
