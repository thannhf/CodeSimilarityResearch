# Unified Pair Schema Design

## Objective
Design a versioned, unified pair schema for POJ-104 and CodeNet Batch1 that preserves dataset-specific semantics, metadata, provenance, and lineage while enabling interoperability. **Critical: Pair labels and dataset splits are separate concepts.**

## 1. Schema Version
- **Name:** unified_pair_schema
- **Version:** 1.0.0
- **Stability:** READ-ONLY (frozen after design review)
- **Scope:** Covers both POJ-104 and CodeNet Batch1 datasets

## 2. Core Fields (Required for All Pairs)

| Field Name | Type | Description | POJ-104 | CodeNet Batch1 | Required? |
|------------|------|-------------|---------|----------------|-----------|
| `pair_id` | string | **Unified pair identifier** — must be unique across the combined dataset. Format: `{dataset_namespace}:{local_pair_id}` | *Not applicable* (POJ-104 has no explicit pair_id) | `pair_{hash}` (e.g., `pair_1d4a56b02788959bf8a6b1e1d6b3515d128d1968158dafe06acf33e08a3b8e71`) | **Required**<br>**Dataset-specific:** POJ-104 requires derivation from `content_sha256` matches |
| `pair_type` | string | **Explicit pair type** — preserves the original pair type from each dataset. POJ-104 has no pair_type concept. CodeNet: `positive` / `negative`. **Do not treat matching integer values as proof of matching semantics.** | *Not applicable* (no pair_type concept) | `positive` / `negative` | **Required**<br>**Dataset-specific:** POJ-104 requires explicit statement of `no_pair_type` |
| `sample_a_id` | string | **First sample in pair** — the "left" sample of the pair. | `poj104_{problem_id}_{nr}` (inferred from `content_sha256` duplicate groups) | `codenet_s{number}` (e.g., `codenet_s551934034`) | **Required** |
| `sample_b_id` | string | **Second sample in pair** — the "right" sample of the pair. | `poj104_{problem_id}_{nr}` (inferred from `content_sha256` duplicate groups; may be same as `sample_a_id` for duplicate groups) | `codenet_s{number}` / `codenet_s{number}_v{XXX}` (variant form) | **Required** |
| `label` | string | **Explicit pair label** — preserves the original label value from each dataset **without inferring semantics from the split**. POJ-104 has no explicit pair label; `split` serves as implicit sample labeling. CodeNet: `0` (negative) / `1` (positive). **Do not infer POJ-104 pair labels from train/validation/test split metadata.** | *Not applicable* (no explicit pair label) | `0` (negative) / `1` (positive) | **Required**<br>**Dataset-specific:** Annotate as `null`/"no_explicit_label" for POJ-104 |
| `dataset_id` | string | **Dataset namespace qualifier** — prevents collisions between POJ-104 and CodeNet. Values: `poj104`, `codenet`. | `poj104` | `codenet` | **Required** |
| `split` | string | **Dataset split assignment** — preserves original split policy. **Do not fabricate validation/test assignments for CodeNet Batch1.** POJ-104: 80/10/10 per problem (train/validation/test). CodeNet Batch1: train-only (100% train). | `train`, `validation`, or `test` (80/10/10 per problem) | `train` only (100%) | **Required** |
| `split_source` | string | **Split policy provenance** — records the origin of the split assignment. POJ-104: `source_splits.csv` with seed 42, group-aware stratified greedy method. CodeNet Batch1: freeze record, all pairs in train. | `source_splits.csv`, seed 42, group-aware stratified greedy | `freeze_record_phase_2.0.8`, all pairs in train | **Optional** |
| `pair_metadata` | string | **Free-form metadata** — any pair-specific metadata not covered by other fields. JSON string format. | *Not applicable* | May contain generation_method, created_seed, etc. from `positive_pairs.csv` / `negative_pairs.csv` | **Optional** |

## 3. Label Normalization (Canonical Representation)

### Principle: Pair labels and dataset splits are separate concepts.

| Aspect | POJ-104 | CodeNet Batch1 | Canonical Treatment |
|--------|---------|----------------|---------------------|
| **Label source** | No explicit pair label; `split` (train/val/test) serves as implicit sample labeling | `label`: 0 (negative) / `1` (positive) explicit pair label | **Keep separate** — do not infer pair labels from split metadata |
| **Label value** | N/A (no pair label concept) | `0` = negative pair, `1` = positive pair | **Preserve original values** — do not map POJ-104 `split` to CodeNet `label` |
| **Label semantics** | Dataset split (train/val/test) = sample grouping | Pair similarity (0 = negative, 1 = positive) | **Two distinct semantic domains** — do not conflate |
| **Canonical representation** | `label: null` / `no_explicit_pair_label` | `label: 0` or `label: 1` | **Preserve original** — do not translate or infer |

### Do Not:
- Infer POJ-104 pair labels from train/validation/test split metadata
- Map CodeNet `label` 0/1 to POJ-104 `split` values
- Assume matching integer values indicate matching semantics

### Do:
- Preserve `label` as dataset-specific original value
- Annotate POJ-104 pairs as `label: null` / `no_explicit_pair_label`
- Annotate CodeNet pairs with their original `label` value (0 or 1)
- Keep `split` metadata completely separate from `label` metadata

## 4. Split Normalization

### Canonical Split Values
| Split Value | Description | POJ-104 | CodeNet Batch1 |
|-------------|-------------|---------|-----------|
| `train` | Training set | 80 per problem (deterministic greedy, seed 42) | 100% of pairs (all pairs in train) |
| `validation` | Validation set | 50 per problem (deterministic, seed 42) | **Not applicable** — Do not fabricate validation/test assignments for CodeNet Batch1 |
| `test` | Test set | 50 per problem (deterministic, seed 42) | **Not applicable** — Do not fabricate validation/test assignments for CodeNet Batch1 |
| `unassigned` | Samples/pairs not assigned to train/val/test | May apply to edge cases | N/A for CodeNet Batch1 (all pairs in train) |

### Split Source Provenance
| Field | POJ-104 | CodeNet Batch1 |
|-------|---------|-----------|
| `split_source` | `source_splits.csv`, seed 42, group-aware stratified greedy | `freeze_record_phase_2.0.8`, all pairs in train |
| `split_enforcement` | Exact 80/10/10 per problem | No split enforcement; all pairs in train |
| `split_per_problem` | Yes, per-problem allocation (400 train / 50 val / 50 test) | N/A (single train split) |

### Do Not:
- Fabricate validation/test assignments for CodeNet Batch1
- Assume CodeNet pairs have validation/test splits
- Force a single split policy that applies to both datasets

## 5. Dataset and Source Namespace

### Dataset-Qualified Sample Identity
| Field | Format | Purpose | Collision Prevention |
|-------|---------|---------|--------------------|
| `sample_id` | `{dataset_namespace}:{local_id}` | Unique across combined dataset | `poj104:` prefix for POJ-104 samples<br>`codenet:` prefix for CodeNet samples |
| `dataset_id` | `poj104` or `codenet` | Explicit dataset qualifier | Prevents `sample_id` collision between datasets |

### Dataset-Qualified Source Identity
| Field | Format | Purpose | Collision Prevention |
|-------|---------|---------|--------------------|
| `source_path` | Dataset-specific relative path | Preserves original file location | Dataset prefix in `sample_id` prevents cross-dataset path collision |
| `original_sample_id` | Dataset-specific | Links variants to originals | `poj104`-prefixed or `codenet`-prefixed |

### Example
- POJ-104: `sample_id: "poj104_1_1001"`, `dataset_id: "poj104"`
- CodeNet: `sample_id: "codenet_s551934034"`, `dataset_id: "codenet"`

## 6. Lineage and Provenance

| Field | Description | POJ-104 | CodeNet Batch1 |
|-------|-------------|---------|-----------|
| `pair_endpoint_provenance` | Source of pair endpoints | Inferred from `content_sha256` duplicate groups | From `positive_pairs.csv` / `negative_pairs.csv` |
| `variant_origin` | How variant was generated | N/A (no variants) | From `variant_registry.csv` `transformation` field +
| `source_hash_purpose` | Purpose of source hash | `content_sha256` = duplicate-detection | `source_sha256` = source integrity;
| `variant_hash_purpose` | Purpose of variant hash | N
