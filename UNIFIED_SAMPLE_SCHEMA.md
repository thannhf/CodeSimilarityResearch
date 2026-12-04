# Unified Sample Schema Design

## Objective
Design a versioned, unified sample schema for POJ-104 and CodeNet Batch1 that preserves dataset-specific semantics, metadata, provenance, and lineage while enabling interoperability.

## 1. Schema Version
- **Name:** unified_sample_schema
- **Version:** 1.0.0
- **Stability:** READ-ONLY (frozen after design review)
- **Scope:** Covers both POJ-104 and CodeNet Batch1 datasets

## 2. Core Fields (Required for All Samples)

| Field Name | Type | Description | POJ-104 | CodeNet Batch1 | Required? |
|------------|------|-------------|---------|----------------|-----------|
| `sample_id` | string | **Unified sample identifier** — must be unique across the combined dataset. Format: `{dataset_namespace}:{local_id}` | `poj104_{problem_id}_{sequential_number}` (e.g., `poj104_1_1001`) | `codenet_s{number}` (e.g., `codenet_s551934034`) | **Required** |
| `dataset_id` | string | **Dataset namespace qualifier** — prevents collisions between POJ-104 and CodeNet. Values: `poj104`, `codenet` | `poj104` | `codenet` | **Required** |
| `problem_id` | string | **Problem identity** — preserves original problem identification from each dataset. POJ-104: integer 1-104. CodeNet: string with `p` prefix (e.g., `p00040`). | `1-104` | `p00040`-`p03221` (12 problems in Batch1) | **Required** |
| `language` | string | **Programming language** — preserves original language designation. POJ-104: `cpp` predominantly, other languages sparse. CodeNet: `C` or `CPP` explicitly. | `cpp` (predominant), others sparse | `C` or `CPP` | **Required** |
| `source_path` | string | **Source file path** — relative path within the dataset. POJ-104: `source/{problem}/{filename}`. CodeNet: `C/pXXX/{filename}` or `CPP/pXXX/{filename}`. | `source/{problem}/{filename}` | `C/pXXX/{filename}` / `CPP/pXXX/{filename}` | **Required** |
| `source_sha256` | string | **Source file SHA-256 hash** — per-file content integrity hash. **Purpose:** file integrity verification. **Must not** be assumed equivalent to CodeNet's `variant_sha256`. | `content_sha256` from `source_splits.csv` | `source_sha256` from `variant_registry.csv` | **Required** |
| `original_sample_id` | string | **Original sample identifier** — for CodeNet Batch1 variants, links to the original sample. For POJ-104, preserves the `original_path` reference concept. | `original_path` reference (e.g., `ProgramData/1/1001.txt`) | `original_sample_id` from `variant_registry.csv` | **Optional**<br>**Dataset-specific:** POJ-104 has no concept of "variant"; CodeNet uses this for variant lineage |
| `variant_id` | string | **Variant identifier** — for CodeNet Batch1, explicit variant ID (e.g., `codenet_s551934034_v001`). For POJ-104, this field is **not applicable** — no variant concept exists. | *Not applicable* (no variant concept) | `codenet_s{number}_v{XXX}` | **Optional**<br>**Dataset-specific:** CodeNet only |
| `content_sha256` | string | **Content hash metadata** — preserves the original hash from each dataset's metadata. **Purpose:** duplicate-detection and integrity. **Must not** be assumed equivalent to CodeNet's `variant_sha256`. | `content_sha256` from `source_splits.csv` (one hash per file) | `variant_sha256` from `variant_registry.csv` (per-file + per-variant) | **Optional**<br>**Hash-purpose-tagged:** POJ-104 = duplicate-detection; CodeNet = variant integrity |
| `split` | string | **Dataset split assignment** — preserves original split policy. POJ-104: 80/10/10 per problem (train/validation/test). CodeNet Batch1: train-only (100% train). **Do not fabricate validation/test assignments for CodeNet.** | `train`, `validation`, or `test` (80/10/10 per problem) | `train` only (100%) | **Required** |
| `split_source` | string | **Split policy provenance** — records the origin of the split assignment. POJ-104: `source_splits.csv` with seed 42, group-aware stratified greedy method. CodeNet Batch1: freeze record, all pairs in train. | `source_splits.csv`, seed 42, group-aware stratified greedy | `freeze_record_phase_2.0.8`, all pairs in train | **Optional** |
| `pair_label` | string | **Explicit pair label** — preserves the original label value from each dataset **without inferring semantics from the split**. POJ-104: no explicit pair label; `split` serves as implicit sample labeling. CodeNet: `label` 0 (negative) / 1 (positive). **Do not infer POJ-104 pair labels from train/validation/test split metadata.** | *Not applicable* (no pair label concept) | `0` (negative) / `1` (positive) | **Optional** |
| `pair_type` | string | **Explicit pair type** — preserves the original pair type from each dataset. POJ-104: no pair_type concept. CodeNet: `positive` / `negative`. **Do not treat matching integer values as proof of matching semantics.** | *Not applicable* (no pair_type concept) | `positive` / `negative` | **Optional** |

## 3. Dataset-Specific Fields (Preserved as Metadata)

| Field | Description | Preserved From | Usage |
|-------|-------------|----------------|-------|
| `original_path` | Original path reference (POJ-104: `ProgramData/{problem}/{filename}`) | POJ-104 `samples.csv` | Historical provenance; may be mapped to `original_sample_id` in CodeNet context |
| `variant_target_count` | Target variants per original sample | CodeNet Batch1 config: 2 variants per sample | Dataset-specific metadata; POJ-104 has no variant concept |
| `variant_accepted_count` | Accepted variants count | CodeNet Batch1 variant generation report: 11 accepted out of 24 target | Dataset-specific metadata; POJ-104 has no variant concept |
| `duplicate_group_id` | Duplicate group identification | POJ-104: 5 groups of 2 samples with identical `content_sha256` | Dataset-specific metadata; CodeNet has no duplicate groups in the same sense |
| `split_version` | Schema version of split assignment | POJ-104: `1.0.0` (from `split_version` in `source_splits.csv`) | Preserves split assignment provenance |
| `freeze_record` | CodeNet freeze record metadata | CodeNet: `BATCH1_FREEZE_RECORD.json` | Dataset-specific metadata; POJ-104 has no freeze record |

## 4. Lineage and Provenance

| Field | Description | POJ-104 | CodeNet Batch1 |
|-------|-------------|---------|-----------|
| `lineage` | Chain of provenance tracking | `sample_id → source_splits.csv (content_sha256) → duplicate_group_id → split_assignment` | `selection_manifest.sample_id → variant_registry.original_sample_id → variant_registry.variant_id → variant_files (relative_path + SHA-256) → positive_pairs/negative_pairs (sample_a_id/sample_b_id)` |
| `original_sample_id` | Base sample ID from which variants derive | N/A (no variants) | `variant_registry.original_sample_id` |
| `variant_hash_purpose` | Purpose of hash fields | `content_sha256` = duplicate-detection | `source_sha256` = source integrity; `variant_sha256` = variant integrity |
| `duplicate_detection_metadata` | Duplicate group information | 5 groups of 2 samples with identical `content_sha256` | N/A (no duplicate groups in CodeNet Batch1) |

## 5. Schema Versioning Policy

- **Initial version:** 1.0.0
- **Version bumps:** Only for structural changes that cannot be resolved through field-level documentation or mapping
- **Backward compatibility:** Minor version changes (e.g., 1.0.0 → 1.1.0) preserve all existing field mappings; major version changes (e.g., 1.0.0 → 2.0.0) require mapping documentation
- **Deprecation:** Fields marked "dataset-specific" may be deprecated in favor of mapping to original dataset fields

## 6. Key Design Principles

1. **Dataset-qualified IDs:** All `sample_id` values must include a `dataset_id` prefix or equivalent disambiguation to prevent collisions between POJ-104 and CodeNet Batch1.

2. **Hash purpose tagging:** Each hash field must be accompanied by a `hash_purpose` annotation or equivalent documentation clarifying its role (duplicate-detection, source-integrity, variant-integrity, pair-identity). Never assume two SHA-256 fields are equivalent solely because they use the same algorithm.

3. **Split/pair-label separation:** The `split` field and `pair_label`/`pair_type` fi
